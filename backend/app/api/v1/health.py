"""
JeevanSetu – Health Check Router (Phase 1)

GET /api/v1/health
- Pings PostgreSQL and MongoDB
- Returns structured connectivity status

DB ping functions are referenced at module level so tests can monkeypatch them.
Actual DB driver import remains lazy (inside each ping function implementation).
"""

import platform
import sys
from datetime import datetime, timezone

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.core.config import settings

router = APIRouter(prefix="/api/v1", tags=["Health"])

# Module-level references – tests monkeypatch these names
async def ping_postgres():
    from app.db.postgres import ping_postgres as _pg
    return await _pg()

async def ping_mongodb():
    from app.db.mongodb import ping_mongodb as _mg
    return await _mg()


@router.get(
    "/health",
    summary="System Health Check",
    description=(
        "Verifies connectivity to PostgreSQL and MongoDB, "
        "and returns system and runtime information."
    ),
    response_description="Health status of all sub-systems.",
)
async def health_check():
    pg_ok = await ping_postgres()
    mongo_ok = await ping_mongodb()

    overall_status = "healthy" if (pg_ok and mongo_ok) else "degraded"
    http_status = 200 if overall_status == "healthy" else 503

    payload = {
        "status": overall_status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "application": {
            "name": settings.app_title,
            "version": settings.app_version,
            "environment": settings.app_env,
        },
        "databases": {
            "postgresql": {
                "status": "connected" if pg_ok else "unreachable",
                "host": settings.postgres_host,
                "port": settings.postgres_port,
                "database": settings.postgres_db,
            },
            "mongodb": {
                "status": "connected" if mongo_ok else "unreachable",
                "host": settings.mongo_host,
                "port": settings.mongo_port,
                "database": settings.mongo_db,
            },
        },
        "runtime": {
            "python": sys.version,
            "platform": platform.system(),
        },
    }

    return JSONResponse(content=payload, status_code=http_status)
