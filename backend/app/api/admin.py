"""
MedFed Admin API
"""
from fastapi import APIRouter, Depends, HTTPException

from app.auth.dependencies import require_admin
from app.database import get_db
from app.federated.server import get_federated_server
from app.federated.client_manager import get_client_manager
from app.datasets.diabetes_loader import DiabetesDataLoader
from app.datasets.xray_loader import XRayDataLoader

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/users")
async def list_users(current_user: dict = Depends(require_admin)):
    db = get_db()
    cursor = db.users.find({}, {"_id": 0, "password_hash": 0})
    users = await cursor.to_list(length=100)
    return {"users": users, "total": len(users)}


@router.delete("/users/{user_id}")
async def delete_user(user_id: str, current_user: dict = Depends(require_admin)):
    db = get_db()
    result = await db.users.delete_one({"user_id": user_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": f"User {user_id} deleted"}


@router.get("/overview")
async def admin_overview(current_user: dict = Depends(require_admin)):
    db = get_db()
    user_count = await db.users.count_documents({})
    server = get_federated_server()
    sessions = server.get_all_sessions()
    cm = get_client_manager()

    return {
        "total_users": user_count,
        "total_sessions": len(sessions),
        "hospitals": cm.get_all_clients(),
        "diabetes_dataset": DiabetesDataLoader().get_info(),
        "xray_dataset": XRayDataLoader().get_info(),
        "sessions_summary": [
            {
                "session_id": s["session_id"],
                "status": s["status"],
                "dataset": s.get("dataset_type"),
                "strategy": s.get("strategy"),
                "rounds": s.get("current_round"),
            }
            for s in sessions
        ],
    }
