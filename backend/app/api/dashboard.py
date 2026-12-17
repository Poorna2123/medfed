"""
MedFed Dashboard API
"""
from fastapi import APIRouter, Depends

from app.auth.dependencies import require_any_role
from app.federated.server import get_federated_server
from app.federated.client_manager import get_client_manager
from app.datasets.diabetes_loader import get_diabetes_loader
from app.datasets.xray_loader import get_xray_loader

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/summary")
async def get_summary(current_user: dict = Depends(require_any_role)):
    server = get_federated_server()
    client_manager = get_client_manager()
    sessions = server.get_all_sessions()

    completed = [s for s in sessions if s["status"] == "completed"]
    active = [s for s in sessions if s["status"] == "training"]

    # Aggregate metrics from completed sessions
    latest_accuracy = None
    latest_loss = None
    total_rounds = 0
    suspicious_clients = 0

    if completed:
        last_session = completed[-1]
        round_metrics = last_session.get("round_metrics", [])
        training_rounds = [r for r in round_metrics if "global_accuracy" in r and r.get("type") != "final_test"]
        if training_rounds:
            latest_accuracy = training_rounds[-1].get("global_accuracy")
            latest_loss = training_rounds[-1].get("global_loss")
            total_rounds = len(training_rounds)
        security_events = last_session.get("security_events", [])
        suspicious_clients = len(set(e.get("client_id") for e in security_events))

    clients = client_manager.get_all_clients()
    active_clients = len([c for c in clients if c["status"] in ("online", "training")])

    # Communication overhead
    total_bytes = sum(c.get("communication_bytes", 0) for c in clients)

    return {
        "total_hospitals": len(clients),
        "active_clients": active_clients,
        "federated_rounds": total_rounds,
        "global_accuracy": latest_accuracy,
        "global_loss": latest_loss,
        "dp_enabled": True,
        "secure_aggregation": True,
        "suspicious_clients": suspicious_clients,
        "communication_bytes": total_bytes,
        "active_sessions": len(active),
        "completed_sessions": len(completed),
        "disclaimer": "Simulated Federated Healthcare Environment. For Educational and Research Purposes Only.",
        "raw_data_shared": False,
    }


@router.get("/metrics")
async def get_metrics(current_user: dict = Depends(require_any_role)):
    server = get_federated_server()
    sessions = server.get_all_sessions()
    completed = [s for s in sessions if s["status"] in ("completed", "training")]
    if not completed:
        return {"available": False, "message": "No training results available. Start a federated training session."}

    last_session = completed[-1]
    round_metrics = [
        r for r in last_session.get("round_metrics", [])
        if "global_accuracy" in r and r.get("type") != "final_test"
    ]

    return {
        "available": True,
        "session_id": last_session["session_id"],
        "strategy": last_session.get("strategy"),
        "dataset_type": last_session.get("dataset_type"),
        "round_metrics": round_metrics,
        "client_metrics": last_session.get("client_metrics", []),
        "security_events": last_session.get("security_events", []),
    }
