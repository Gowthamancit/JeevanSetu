"""
JeevanSetu – MongoDB Async Client (Motor) (Phase 1)

Provides an async MongoDB client via Motor and a health ping utility.
"""

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.core.config import settings

_client: AsyncIOMotorClient | None = None


def get_mongo_client() -> AsyncIOMotorClient:
    """Return or create the singleton Motor client."""
    global _client
    if _client is None:
        _client = AsyncIOMotorClient(
            settings.mongo_uri,
            serverSelectionTimeoutMS=5000,
            connectTimeoutMS=5000,
        )
    return _client


def get_mongo_db() -> AsyncIOMotorDatabase:
    """Return the application's MongoDB database."""
    return get_mongo_client()[settings.mongo_db]


# ── Collections ───────────────────────────────────────────────────────────────
def get_lab_reports_collection():
    return get_mongo_db()["Raw_Lab_Reports"]


def get_donor_logs_collection():
    return get_mongo_db()["Donor_Activity_Logs"]


# ── Health-check ping ─────────────────────────────────────────────────────────
async def ping_mongodb() -> bool:
    """Return True if MongoDB is reachable."""
    try:
        client = get_mongo_client()
        await client.admin.command("ping")
        return True
    except Exception:
        return False


async def close_mongo_connection():
    """Cleanly close the Motor client on app shutdown."""
    global _client
    if _client:
        _client.close()
        _client = None
