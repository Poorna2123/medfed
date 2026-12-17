"""
MedFed Audit Logger
Records important events to MongoDB and in-memory buffer.
"""
import logging
from datetime import datetime, timezone
from typing import Optional

from app.database import get_db

logger = logging.getLogger(__name__)

# In-memory fallback if DB not ready
_audit_buffer = []


async def log_event(
    action: str,
    user_id: Optional[str] = None,
    user_email: Optional[str] = None,
    role: Optional[str] = None,
    client_id: Optional[str] = None,
    session_id: Optional[str] = None,
    status: str = "success",
    details: Optional[dict] = None,
):
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action": action,
        "user_id": user_id,
        "user_email": user_email,
        "role": role,
        "client_id": client_id,
        "session_id": session_id,
        "status": status,
        "details": details or {},
    }
    try:
        db = get_db()
        await db.audit_logs.insert_one(event)
    except Exception as e:
        logger.warning(f"Audit DB write failed, buffering: {e}")
        _audit_buffer.append(event)


async def get_recent_logs(limit: int = 100, skip: int = 0) -> list:
    try:
        db = get_db()
        cursor = db.audit_logs.find({}, {"_id": 0}).sort("timestamp", -1).skip(skip).limit(limit)
        return await cursor.to_list(length=limit)
    except Exception:
        return list(reversed(_audit_buffer[-limit:]))
