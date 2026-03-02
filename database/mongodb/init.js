// ============================================================
// JeevanSetu – MongoDB Initialization Script (Phase 1)
// Database: jeevansetu_mongo
// ============================================================

db = db.getSiblingDB(process.env.MONGO_INITDB_DATABASE || "jeevansetu_mongo");

// ─── Collection: Raw_Lab_Reports ────────────────────────────────────────────
db.createCollection("Raw_Lab_Reports", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["patient_pg_id", "report_type", "report_date", "raw_content", "uploaded_at"],
      properties: {
        patient_pg_id: {
          bsonType: "string",
          description: "UUID reference to patients.id in PostgreSQL – required"
        },
        report_type: {
          bsonType: "string",
          enum: [
            "CBC", "Serum_Ferritin", "LFT", "RFT", "Hemoglobin_Electrophoresis",
            "Genetic_Panel", "Iron_Studies", "Echocardiogram", "MRI_T2Star",
            "Crossmatch", "Direct_Coombs", "Full_Panel", "Other"
          ],
          description: "Lab report category – required"
        },
        report_date: {
          bsonType: "date",
          description: "Date the lab report was produced – required"
        },
        raw_content: {
          bsonType: "object",
          description: "Raw key-value pairs parsed from the lab instrument or PDF"
        },
        ocr_text: {
          bsonType: "string",
          description: "Full OCR-extracted text from scanned reports"
        },
        file_url: {
          bsonType: "string",
          description: "Secure S3/GCS URL for the original uploaded document"
        },
        file_hash_sha256: {
          bsonType: "string",
          description: "SHA-256 hash of the original file for tamper detection"
        },
        lab_name: { bsonType: "string" },
        technician_id: { bsonType: "string" },
        processing_status: {
          bsonType: "string",
          enum: ["Pending", "Processing", "Parsed", "AI_Analyzed", "Error"],
          description: "Pipeline status"
        },
        ai_extracted_values: {
          bsonType: "object",
          description: "AI/NLP-extracted structured values from raw_content"
        },
        anomaly_flags: {
          bsonType: "array",
          items: { bsonType: "string" },
          description: "Flags raised by AI anomaly detection"
        },
        // PII encrypted at app layer
        patient_name_enc: { bsonType: "string" },
        uploaded_at: { bsonType: "date" },
        updated_at: { bsonType: "date" }
      }
    }
  },
  validationLevel: "moderate",
  validationAction: "warn"
});

// Indexes for Raw_Lab_Reports
db.Raw_Lab_Reports.createIndex({ patient_pg_id: 1, report_date: -1 });
db.Raw_Lab_Reports.createIndex({ report_type: 1 });
db.Raw_Lab_Reports.createIndex({ processing_status: 1 });
db.Raw_Lab_Reports.createIndex({ uploaded_at: -1 });
db.Raw_Lab_Reports.createIndex({ file_hash_sha256: 1 }, { unique: true, sparse: true });

print("✅ Raw_Lab_Reports collection created with indexes.");

// ─── Collection: Donor_Activity_Logs ────────────────────────────────────────
db.createCollection("Donor_Activity_Logs", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["donor_id", "activity_type", "activity_timestamp"],
      properties: {
        donor_id: {
          bsonType: "string",
          description: "Unique donor identifier (internal or blood-bank ID) – required"
        },
        activity_type: {
          bsonType: "string",
          enum: [
            "Registration", "Eligibility_Check", "Donation", "Deferral",
            "Appointment_Scheduled", "Appointment_Cancelled", "Reminder_Sent",
            "Reward_Issued", "Profile_Update"
          ],
          description: "Type of donor activity – required"
        },
        activity_timestamp: {
          bsonType: "date",
          description: "UTC timestamp of the activity – required"
        },
        // PII encrypted at app layer
        donor_name_enc: { bsonType: "string" },
        donor_phone_enc: { bsonType: "string" },
        donor_email_enc: { bsonType: "string" },
        blood_group: {
          bsonType: "string",
          enum: ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
        },
        donation_center: { bsonType: "string" },
        units_donated: { bsonType: "double" },
        hemoglobin_at_donation: { bsonType: "double" },
        deferral_reason: { bsonType: "string" },
        reward_points: { bsonType: "int" },
        campaign_id: { bsonType: "string" },
        geolocation: {
          bsonType: "object",
          properties: {
            lat: { bsonType: "double" },
            lng: { bsonType: "double" },
            city: { bsonType: "string" }
          }
        },
        notes: { bsonType: "string" },
        created_at: { bsonType: "date" },
        updated_at: { bsonType: "date" }
      }
    }
  },
  validationLevel: "moderate",
  validationAction: "warn"
});

// Indexes for Donor_Activity_Logs
db.Donor_Activity_Logs.createIndex({ donor_id: 1, activity_timestamp: -1 });
db.Donor_Activity_Logs.createIndex({ blood_group: 1 });
db.Donor_Activity_Logs.createIndex({ activity_type: 1 });
db.Donor_Activity_Logs.createIndex({ activity_timestamp: -1 });
db.Donor_Activity_Logs.createIndex({ campaign_id: 1 }, { sparse: true });
db.Donor_Activity_Logs.createIndex(
  { "geolocation.city": 1, blood_group: 1 },
  { name: "idx_city_blood_group" }
);

print("✅ Donor_Activity_Logs collection created with indexes.");
print("✅ JeevanSetu MongoDB initialization complete.");
