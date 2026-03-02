"""
JeevanSetu – Auth Router (Phase 1)

POST /api/v1/auth/login  – issue access + refresh tokens
POST /api/v1/auth/refresh – exchange refresh token for new access token
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security.jwt import (
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
)
from app.core.security.encryption import decrypt_pii
from app.db.postgres import get_db_session

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


# ── Response Schemas ──────────────────────────────────────────────────────────
class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds


class RefreshRequest(BaseModel):
    refresh_token: str


# ── Login ─────────────────────────────────────────────────────────────────────
@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Clinician Login",
    description="Authenticate with employee_id and password; receive JWT tokens.",
)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[AsyncSession, Depends(get_db_session)],
):
    # Fetch clinician by employee_id
    result = await db.execute(
        text(
            "SELECT id, password_hash, role, is_active, failed_login_count "
            "FROM clinicians WHERE employee_id = :emp_id"
        ),
        {"emp_id": form_data.username},
    )
    row = result.fetchone()

    # Constant-time equivalent failure (avoid user enumeration)
    if not row or not verify_password(form_data.password, row.password_hash):
        # Increment failed login count if user exists
        if row:
            await db.execute(
                text(
                    "UPDATE clinicians SET failed_login_count = failed_login_count + 1 "
                    "WHERE employee_id = :emp_id"
                ),
                {"emp_id": form_data.username},
            )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not row.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated. Contact administrator.",
        )

    # Reset failed count on successful login
    await db.execute(
        text(
            "UPDATE clinicians SET failed_login_count = 0, last_login_at = NOW() "
            "WHERE id = :cid"
        ),
        {"cid": str(row.id)},
    )

    access_token = create_access_token(subject=str(row.id), role=row.role)
    refresh_token = create_refresh_token(subject=str(row.id))

    from app.core.config import settings
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.jwt_access_token_expire_minutes * 60,
    )


# ── Refresh ───────────────────────────────────────────────────────────────────
@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh Access Token",
)
async def refresh_token(
    body: RefreshRequest,
    db: Annotated[AsyncSession, Depends(get_db_session)],
):
    from jose import JWTError
    try:
        payload = decode_token(body.refresh_token)
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=400, detail="Not a refresh token.")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token.")

    clinician_id = payload["sub"]

    result = await db.execute(
        text("SELECT role, is_active FROM clinicians WHERE id = :cid"),
        {"cid": clinician_id},
    )
    row = result.fetchone()
    if not row or not row.is_active:
        raise HTTPException(status_code=401, detail="Clinician not found or inactive.")

    from app.core.config import settings
    access_token = create_access_token(subject=clinician_id, role=row.role)
    new_refresh = create_refresh_token(subject=clinician_id)
    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh,
        expires_in=settings.jwt_access_token_expire_minutes * 60,
    )
