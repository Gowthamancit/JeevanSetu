-- ============================================================
-- JeevanSetu – PostgreSQL Schema (Phase 1)
-- Database: jeevansetu_pg
-- ============================================================

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ─── ENUM Types ─────────────────────────────────────────────
CREATE TYPE blood_group_enum AS ENUM (
    'A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'
);

CREATE TYPE thalassemia_type_enum AS ENUM (
    'Alpha_Major', 'Alpha_Minor', 'Beta_Major', 'Beta_Minor',
    'Beta_Intermediate', 'HbE_Beta', 'Unknown'
);

CREATE TYPE transfusion_status_enum AS ENUM (
    'Scheduled', 'In_Progress', 'Completed', 'Adverse_Reaction', 'Cancelled'
);

CREATE TYPE clinician_role_enum AS ENUM (
    'Hematologist', 'Pediatrician', 'General_Physician',
    'Nurse', 'Lab_Technician', 'Admin'
);

-- ============================================================
-- TABLE: clinicians
-- ============================================================
CREATE TABLE IF NOT EXISTS clinicians (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    employee_id         VARCHAR(50)  UNIQUE NOT NULL,
    -- PII fields stored AES-256 encrypted (handled at app layer)
    full_name_enc       TEXT         NOT NULL,   -- encrypted
    email_enc           TEXT         NOT NULL,   -- encrypted
    phone_enc           TEXT,                    -- encrypted
    role                clinician_role_enum NOT NULL DEFAULT 'General_Physician',
    department          VARCHAR(100),
    hospital_name       VARCHAR(200) NOT NULL,
    license_number      VARCHAR(100) UNIQUE,
    is_active           BOOLEAN      NOT NULL DEFAULT TRUE,
    -- Auth
    password_hash       TEXT         NOT NULL,
    last_login_at       TIMESTAMPTZ,
    failed_login_count  INTEGER      NOT NULL DEFAULT 0,
    -- Audit
    created_at          TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    created_by          UUID         REFERENCES clinicians(id)
);

CREATE INDEX idx_clinicians_employee_id ON clinicians(employee_id);
CREATE INDEX idx_clinicians_role        ON clinicians(role);

-- ============================================================
-- TABLE: patients
-- ============================================================
CREATE TABLE IF NOT EXISTS patients (
    id                     UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_code           VARCHAR(50)  UNIQUE NOT NULL,  -- JS-2025-XXXXX
    -- PII encrypted at application layer (AES-256)
    full_name_enc          TEXT         NOT NULL,
    date_of_birth_enc      TEXT         NOT NULL,
    aadhaar_hash           TEXT,        -- SHA-256 hash of Aadhaar (never raw)
    phone_enc              TEXT,
    email_enc              TEXT,
    address_enc            TEXT,
    guardian_name_enc      TEXT,
    guardian_phone_enc     TEXT,
    -- Clinical (non-PII – stored plaintext)
    blood_group            blood_group_enum,
    thalassemia_type       thalassemia_type_enum NOT NULL DEFAULT 'Unknown',
    diagnosis_date         DATE,
    weight_kg              NUMERIC(5,2),
    height_cm              NUMERIC(5,2),
    spleen_size_cm         NUMERIC(5,2),
    ferritin_level         NUMERIC(8,2),    -- ng/mL
    hemoglobin_baseline    NUMERIC(4,2),    -- g/dL
    pre_transfusion_hb     NUMERIC(4,2),
    chelation_therapy      VARCHAR(100),
    -- AI Risk Scores (updated by ML pipeline)
    risk_score             NUMERIC(5,4) DEFAULT 0.0,  -- 0.0 – 1.0
    next_transfusion_pred  DATE,
    -- Relationships
    primary_clinician_id   UUID REFERENCES clinicians(id) ON DELETE SET NULL,
    -- Audit
    is_active              BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at             TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at             TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_patients_code             ON patients(patient_code);
CREATE INDEX idx_patients_thal_type        ON patients(thalassemia_type);
CREATE INDEX idx_patients_primary_clinician ON patients(primary_clinician_id);
CREATE INDEX idx_patients_risk_score        ON patients(risk_score DESC);

-- ============================================================
-- TABLE: transfusion_history
-- ============================================================
CREATE TABLE IF NOT EXISTS transfusion_history (
    id                    UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id            UUID         NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    clinician_id          UUID         REFERENCES clinicians(id) ON DELETE SET NULL,
    transfusion_date      DATE         NOT NULL,
    units_transfused      NUMERIC(4,2) NOT NULL,           -- units of packed RBC
    pre_hb                NUMERIC(4,2),                   -- g/dL before
    post_hb               NUMERIC(4,2),                   -- g/dL after
    blood_bank_id         VARCHAR(100),
    blood_bag_id          VARCHAR(100),
    crossmatch_result     VARCHAR(50),
    reaction_observed     BOOLEAN      NOT NULL DEFAULT FALSE,
    reaction_details      TEXT,
    ferritin_post         NUMERIC(8,2),
    chelation_given       BOOLEAN      NOT NULL DEFAULT FALSE,
    chelation_drug        VARCHAR(100),
    chelation_dose_mg     NUMERIC(8,2),
    hospital              VARCHAR(200),
    status                transfusion_status_enum NOT NULL DEFAULT 'Scheduled',
    notes                 TEXT,
    raw_report_mongo_id   VARCHAR(36),  -- Reference to MongoDB raw lab report
    -- Audit
    created_at            TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at            TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_transfusion_patient_id    ON transfusion_history(patient_id);
CREATE INDEX idx_transfusion_date          ON transfusion_history(transfusion_date DESC);
CREATE INDEX idx_transfusion_clinician_id  ON transfusion_history(clinician_id);
CREATE INDEX idx_transfusion_status        ON transfusion_history(status);

-- ============================================================
-- Trigger: auto-update updated_at timestamp
-- ============================================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_clinicians_updated_at
    BEFORE UPDATE ON clinicians
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER trg_patients_updated_at
    BEFORE UPDATE ON patients
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER trg_transfusion_updated_at
    BEFORE UPDATE ON transfusion_history
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================================
-- Seed: one default super-admin clinician (password: Admin@JeevanSetu1)
-- Password stored as bcrypt hash (generated externally)
-- ============================================================
INSERT INTO clinicians (
    employee_id, full_name_enc, email_enc, role,
    hospital_name, license_number, password_hash
) VALUES (
    'JS-ADMIN-001',
    'ENCRYPTED:U2FsdGVkX1+admin_fullname',    -- placeholder; real value encrypted at runtime
    'ENCRYPTED:U2FsdGVkX1+admin_email',
    'Admin',
    'JeevanSetu Central Hospital',
    'LIC-ADMIN-001',
    '$2b$12$placeholderHashWillBeReplacedOnFirstRun'
) ON CONFLICT (employee_id) DO NOTHING;
