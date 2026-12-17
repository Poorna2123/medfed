"""
MedFed MongoDB Database Layer
Provides async MongoDB client via Motor.
"""
import logging
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo.errors import ConnectionFailure
from app.config import settings

logger = logging.getLogger(__name__)

_client: AsyncIOMotorClient = None
_db: AsyncIOMotorDatabase = None


async def connect_db():
    """Establish MongoDB connection."""
    global _client, _db
    try:
        _client = AsyncIOMotorClient(settings.MONGODB_URI, serverSelectionTimeoutMS=5000)
        await _client.admin.command("ping")
        _db = _client[settings.DB_NAME]
        logger.info(f"Connected to MongoDB: {settings.MONGODB_URI}")
        await _ensure_indexes()
    except ConnectionFailure as e:
        logger.error(f"MongoDB connection failed: {e}")
        raise


async def disconnect_db():
    """Close MongoDB connection."""
    global _client
    if _client:
        _client.close()
        logger.info("MongoDB connection closed")


def get_db() -> AsyncIOMotorDatabase:
    """Return the active database instance."""
    if _db is None:
        raise RuntimeError("Database not connected. Call connect_db() first.")
    return _db


async def _ensure_indexes():
    """Create required indexes."""
    db = get_db()
    await db.users.create_index("email", unique=True)
    await db.training_sessions.create_index("session_id", unique=True)
    await db.federated_rounds.create_index([("session_id", 1), ("round_number", 1)])
    await db.audit_logs.create_index("timestamp")
    await db.security_events.create_index("timestamp")
    await db.predictions.create_index("timestamp")
    logger.info("Database indexes ensured")
