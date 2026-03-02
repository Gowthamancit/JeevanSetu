"""
JeevanSetu – FastAPI Security Dependencies (Phase 1)

Provides:
- get_current_clinician: Bearer-token guard for protected routes
- require_role: Role-based access control decorator
"""

from typing import Annotated, List

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError

from app.core.security.jwt import decode_token

bearer_scheme = HTTPBearer(auto_error=True)


async def get_current_clinician(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
) -> dict:
    """
    Validate the Bearer JWT and return the decoded payload.

    Raises HTTP 401 on any validation failure.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_token(credentials.credentials)
        if payload.get("type") != "access":
            raise credentials_exception
        return payload
    except JWTError:
        raise credentials_exception


def require_role(allowed_roles: List[str]):
    """
    Factory that returns a dependency checking the caller's role.

    Usage:
        @router.get("/admin-only", dependencies=[Depends(require_role(["Admin"]))])
    """
    async def role_guard(
        current_user: Annotated[dict, Depends(get_current_clinician)],
    ) -> dict:
        if current_user.get("role") not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required roles: {allowed_roles}",
            )
        return current_user

    return role_guard
