"""
JeevanSetu – Phase 1 Unit Tests

Tests:
1. AES-256-GCM encryption / decryption round-trips
2. JWT creation and validation
3. Password hashing and verification
4. Health endpoint schema validation (mocked DB calls)
"""

import os
import sys
import pytest

# ── Allow imports from backend/ ──────────────────────────────────────────────
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# Patch settings before importing security modules
os.environ.update(
    {
        "POSTGRES_USER": "test_user",
        "POSTGRES_PASSWORD": "test_pass",
        "POSTGRES_DB": "test_db",
        "POSTGRES_HOST": "localhost",
        "MONGO_USER": "test_mongo",
        "MONGO_PASSWORD": "test_mongo_pass",
        "MONGO_DB": "test_mongo_db",
        "MONGO_HOST": "localhost",
        "JWT_SECRET_KEY": "TestSecret_JeevanSetu_32chars!!!",
        "JWT_ALGORITHM": "HS256",
        "JWT_ACCESS_TOKEN_EXPIRE_MINUTES": "60",
        "JWT_REFRESH_TOKEN_EXPIRE_DAYS": "7",
        "AES_ENCRYPTION_KEY": "JeevanSetuAES256EncKey2025XY1234",
    }
)

from app.core.security.encryption import encrypt_pii, decrypt_pii
from app.core.security.jwt import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)


# ═══════════════════════════════════════════════════════════════════════════════
# 1. AES-256-GCM Encryption Tests
# ═══════════════════════════════════════════════════════════════════════════════
class TestEncryption:
    def test_encrypt_returns_prefix(self):
        token = encrypt_pii("Rajesh Kumar")
        assert token.startswith("AES256GCM:"), "Encrypted token must carry AES256GCM: prefix"

    def test_roundtrip_name(self):
        plain = "Priya Thalassemia Patient"
        assert decrypt_pii(encrypt_pii(plain)) == plain

    def test_roundtrip_phone(self):
        plain = "+91-9876543210"
        assert decrypt_pii(encrypt_pii(plain)) == plain

    def test_roundtrip_aadhaar_like(self):
        plain = "1234 5678 9012"
        assert decrypt_pii(encrypt_pii(plain)) == plain

    def test_different_ciphertexts_for_same_input(self):
        """Each encryption must produce a unique ciphertext (random nonce)."""
        plain = "SamePlaintext"
        ct1 = encrypt_pii(plain)
        ct2 = encrypt_pii(plain)
        assert ct1 != ct2, "Two encryptions of the same plaintext must differ"

    def test_tampered_ciphertext_raises(self):
        token = encrypt_pii("SensitiveData")
        # Flip last character
        tampered = token[:-1] + ("A" if token[-1] != "A" else "B")
        with pytest.raises((ValueError, Exception)):
            decrypt_pii(tampered)

    def test_empty_string_passthrough(self):
        assert encrypt_pii("") == ""
        assert decrypt_pii("") == ""

    def test_unicode_pii(self):
        plain = "राजेश कुमार"  # Hindi name
        assert decrypt_pii(encrypt_pii(plain)) == plain


# ═══════════════════════════════════════════════════════════════════════════════
# 2. JWT Tests
# ═══════════════════════════════════════════════════════════════════════════════
class TestJWT:
    def test_access_token_decode(self):
        token = create_access_token("clinician-uuid-123", "Hematologist")
        payload = decode_token(token)
        assert payload["sub"] == "clinician-uuid-123"
        assert payload["role"] == "Hematologist"
        assert payload["type"] == "access"
        assert payload["iss"] == "JeevanSetu-API-v1"

    def test_refresh_token_decode(self):
        token = create_refresh_token("clinician-uuid-456")
        payload = decode_token(token)
        assert payload["sub"] == "clinician-uuid-456"
        assert payload["type"] == "refresh"

    def test_tampered_token_raises(self):
        from jose import JWTError
        token = create_access_token("uid", "Admin")
        tampered = token[:-5] + "XXXXX"
        with pytest.raises(JWTError):
            decode_token(tampered)

    def test_access_vs_refresh_type_distinction(self):
        access = create_access_token("uid", "Nurse")
        refresh = create_refresh_token("uid")
        assert decode_token(access)["type"] == "access"
        assert decode_token(refresh)["type"] == "refresh"


# ═══════════════════════════════════════════════════════════════════════════════
# 3. Password Hashing Tests
# ═══════════════════════════════════════════════════════════════════════════════
class TestPasswordHashing:
    def test_hash_is_not_plaintext(self):
        pwd = "SecurePassw0rd!"
        hashed = hash_password(pwd)
        assert hashed != pwd

    def test_correct_password_verifies(self):
        pwd = "CorrectHorseBatteryStaple"
        assert verify_password(pwd, hash_password(pwd)) is True

    def test_wrong_password_fails(self):
        hashed = hash_password("RealPassword")
        assert verify_password("WrongPassword", hashed) is False

    def test_different_hashes_for_same_password(self):
        """bcrypt must produce different hashes (unique salts)."""
        pwd = "SameInput"
        assert hash_password(pwd) != hash_password(pwd)


# ═══════════════════════════════════════════════════════════════════════════════
# 4. Health Endpoint (async, mocked DB)
# ═══════════════════════════════════════════════════════════════════════════════
@pytest.mark.asyncio
async def test_health_endpoint_both_healthy(monkeypatch):
    import app.db.postgres as pg_mod
    import app.db.mongodb as mongo_mod
    from app.api.v1 import health as health_module

    async def mock_ping_pg():
        return True

    async def mock_ping_mongo():
        return True

    monkeypatch.setattr(pg_mod, "ping_postgres", mock_ping_pg)
    monkeypatch.setattr(mongo_mod, "ping_mongodb", mock_ping_mongo)
    monkeypatch.setattr(health_module, "ping_postgres", mock_ping_pg)
    monkeypatch.setattr(health_module, "ping_mongodb", mock_ping_mongo)

    response = await health_module.health_check()
    body = response.body.decode()
    import json
    data = json.loads(body)

    assert data["status"] == "healthy"
    assert data["databases"]["postgresql"]["status"] == "connected"
    assert data["databases"]["mongodb"]["status"] == "connected"
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_health_endpoint_postgres_down(monkeypatch):
    import app.db.postgres as pg_mod
    import app.db.mongodb as mongo_mod
    from app.api.v1 import health as health_module

    async def mock_ping_pg():
        return False

    async def mock_ping_mongo():
        return True

    monkeypatch.setattr(pg_mod, "ping_postgres", mock_ping_pg)
    monkeypatch.setattr(mongo_mod, "ping_mongodb", mock_ping_mongo)
    monkeypatch.setattr(health_module, "ping_postgres", mock_ping_pg)
    monkeypatch.setattr(health_module, "ping_mongodb", mock_ping_mongo)

    response = await health_module.health_check()
    import json
    data = json.loads(response.body.decode())

    assert data["status"] == "degraded"
    assert data["databases"]["postgresql"]["status"] == "unreachable"
    assert response.status_code == 503

