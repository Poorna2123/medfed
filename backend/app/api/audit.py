"""
MedFed Audit Logs API
"""
from fastapi import APIRouter, Depends, Query

from app.auth.dependencies import require_researcher_or_admin
from app.security.audit_logger import get_recent_logs

router = APIRouter(prefix="/api/audit", tags=["audit"])


@router.get("/logs")
async def get_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    skip: int = Query(default=0, ge=0),
    current_user: dict = Depends(require_researcher_or_admin),
):
    logs = await get_recent_logs(limit=limit, skip=skip)
    return {"logs": logs, "total": len(logs), "limit": limit, "skip": skip}
