"""
JeevanSetu – AES-256-GCM Encryption Utility (Phase 1)

All PII (names, dates-of-birth, phone, email, address, Aadhaar) is
encrypted before write and decrypted after read.  We use AES-256-GCM
(authenticated encryption) so any tampering of cipher-text is detected.

Key derivation: the raw 32-byte key from config is used directly.
For production rotate to a KMS-backed key (AWS KMS / GCP CKMS).
"""

import base64
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from app.core.config import settings


def _get_key() -> bytes:
    """Return the raw 32-byte AES key from settings."""
    key = settings.aes_encryption_key.encode("utf-8")
    if len(key) != 32:
        raise ValueError(
            f"AES_ENCRYPTION_KEY must be exactly 32 bytes (got {len(key)})."
        )
    return key


def encrypt_pii(plaintext: str) -> str:
    """
    Encrypt a PII string with AES-256-GCM.

    Returns a base64-encoded string of the format:
        nonce(12 bytes) + ciphertext + tag(16 bytes)
    Prefixed with 'AES256GCM:' for easy identification.
    """
    if not plaintext:
        return plaintext

    key = _get_key()
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)  # 96-bit nonce, unique per encryption
    ciphertext = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), None)
    raw = nonce + ciphertext
    encoded = base64.b64encode(raw).decode("utf-8")
    return f"AES256GCM:{encoded}"


def decrypt_pii(token: str) -> str:
    """
    Decrypt an AES-256-GCM encrypted PII token.

    Raises ValueError on tampered or malformed tokens.
    """
    if not token:
        return token

    if not token.startswith("AES256GCM:"):
        # Not encrypted (legacy / plain text fallback)
        return token

    key = _get_key()
    aesgcm = AESGCM(key)
    encoded = token[len("AES256GCM:"):]
    raw = base64.b64decode(encoded.encode("utf-8"))
    nonce = raw[:12]
    ciphertext = raw[12:]
    try:
        plaintext = aesgcm.decrypt(nonce, ciphertext, None)
        return plaintext.decode("utf-8")
    except Exception as exc:
        raise ValueError(f"PII decryption failed – data may be tampered: {exc}") from exc
