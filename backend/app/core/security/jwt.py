"""
JeevanSetu – JWT Authentication Utility (Phase 1)

Provides:
- Password hashing / verification (bcrypt via passlib)
- Access token creation (15-60 min TTL)
- Refresh token creation (7-day TTL)
- Token decoding and validation
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

from jose import JWTError, jwt
import bcrypt as _bcrypt

from app.core.config import settings

# ── Password Hashing (direct bcrypt – avoids passlib version-detection bug) ──
def hash_password(plain_password: str) -> str:
    """Return a bcrypt hash of the given password."""
    return _bcrypt.hashpw(
        plain_password.encode("utf-8"), _bcrypt.gensalt(rounds=12)
    ).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against its bcrypt hash."""
    return _bcrypt.checkpw(
        plain_password.encode("utf-8"), hashed_password.encode("utf-8")
    )


# ── Token Models ──────────────────────────────────────────────────────────────
def _create_token(
    subject: str,
    token_type: str,
    expires_delta: timedelta,
    extra_claims: Optional[dict] = None,
) -> str:
    """Internal token factory."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,           # clinician UUID or patient UUID
        "type": token_type,       # "access" | "refresh"
        "iat": now,
        "exp": now + expires_delta,
        "iss": "JeevanSetu-API-v1",
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_access_token(subject: str, role: str) -> str:
    """
    Create a short-lived access token.

    :param subject: Clinician/patient UUID string.
    :param role:    User role (Hematologist, Admin, etc.)
    """
    return _create_token(
        subject=subject,
        token_type="access",
        expires_delta=timedelta(minutes=settings.jwt_access_token_expire_minutes),
        extra_claims={"role": role},
    )


def create_refresh_token(subject: str) -> str:
    """
    Create a long-lived refresh token (stored server-side in a refresh-token table).
    """
    return _create_token(
        subject=subject,
        token_type="refresh",
        expires_delta=timedelta(days=settings.jwt_refresh_token_expire_days),
    )


def decode_token(token: str) -> dict:
    """
    Decode and validate a JWT.

    :raises JWTError: if the token is invalid, expired, or tampered.
    :returns: The decoded payload dict.
    """
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"verify_exp": True, "require": ["sub", "type", "iat", "exp", "iss"]},
        )
        return payload
    except JWTError as exc:
        raise JWTError(f"Token validation failed: {exc}") from exc
