"""
MedFed Training API
"""
import asyncio
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect

from app.auth.dependencies import require_any_role, require_researcher_or_admin
from app.federated.server import get_federated_server, TrainingConfig
from app.federated.client_manager import get_client_manager
from app.schemas.training import TrainingStartRequest, TrainingStopRequest
from app.security.audit_logger import log_event

router = APIRouter(prefix="/api/training", tags=["training"])


@router.post("/start")
async def start_training(
    req: TrainingStartRequest,
    current_user: dict = Depends(require_researcher_or_admin),
):
    server = get_federated_server()
    cm = get_client_manager()

    # Reset clients for new session
    cm.reset_clients(req.num_clients)

    config = TrainingConfig(**req.model_dump())
    session = await server.start_training(config)

    await log_event(
        "training_started",
        user_id=current_user.get("user_id"),
        user_email=current_user.get("email"),
        role=current_user.get("role"),
        session_id=session.session_id,
        details=req.model_dump(),
    )

    return {
        "session_id": session.session_id,
        "status": session.status,
        "message": "Federated training started",
        "config": req.model_dump(),
    }


@router.post("/stop")
async def stop_training(
    req: TrainingStopRequest,
    current_user: dict = Depends(require_researcher_or_admin),
):
    server = get_federated_server()
    success = server.stop_training(req.session_id)
    if not success:
        raise HTTPException(status_code=404, detail="Session not found")
    await log_event(
        "training_stopped",
        user_id=current_user.get("user_id"),
        session_id=req.session_id,
    )
    return {"message": "Stop requested", "session_id": req.session_id}


@router.get("/status")
async def get_training_status(
    session_id: Optional[str] = None,
    current_user: dict = Depends(require_any_role),
):
    server = get_federated_server()
    if session_id:
        session = server.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        return session.to_dict()

    # Return latest session
    sessions = server.get_all_sessions()
    if not sessions:
        return {"status": "idle", "message": "No training sessions found"}
    return sessions[-1]


@router.get("/rounds")
async def get_rounds(
    session_id: Optional[str] = None,
    current_user: dict = Depends(require_any_role),
):
    server = get_federated_server()
    if session_id:
        session = server.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        return {
            "round_metrics": session.round_metrics,
            "client_metrics": session.client_metrics,
        }
    sessions = server.get_all_sessions()
    if not sessions:
        return {"round_metrics": [], "client_metrics": []}
    last = sessions[-1]
    return {"round_metrics": last["round_metrics"], "client_metrics": last["client_metrics"]}


@router.get("/sessions")
async def list_sessions(current_user: dict = Depends(require_any_role)):
    server = get_federated_server()
    return {"sessions": server.get_all_sessions()}


@router.websocket("/ws/{session_id}")
async def training_websocket(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for real-time training updates."""
    await websocket.accept()
    server = get_federated_server()

    last_round = -1
    try:
        while True:
            session = server.get_session(session_id)
            if not session:
                await websocket.send_json({"error": "Session not found"})
                break

            data = session.to_dict()
            current_round = session.current_round

            if current_round != last_round or data["status"] in ("completed", "failed", "stopped"):
                await websocket.send_json({
                    "type": "update",
                    "session_id": session_id,
                    "status": data["status"],
                    "current_round": current_round,
                    "total_rounds": data["total_rounds"],
                    "round_metrics": data["round_metrics"][-5:] if data["round_metrics"] else [],
                    "security_events": data["security_events"][-3:] if data["security_events"] else [],
                })
                last_round = current_round

            if data["status"] in ("completed", "failed", "stopped"):
                await websocket.send_json({"type": "finished", "status": data["status"]})
                break

            await asyncio.sleep(1)

    except WebSocketDisconnect:
        pass
