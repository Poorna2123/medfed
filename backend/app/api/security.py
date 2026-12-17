"""
MedFed Security API
"""
from fastapi import APIRouter, Depends

from app.auth.dependencies import require_any_role, require_researcher_or_admin
from app.federated.server import get_federated_server
from app.federated.client_manager import get_client_manager

router = APIRouter(prefix="/api/security", tags=["security"])


@router.get("/summary")
async def security_summary(current_user: dict = Depends(require_any_role)):
    server = get_federated_server()
    sessions = server.get_all_sessions()
    all_events = []
    for s in sessions:
        all_events.extend(s.get("security_events", []))

    suspicious_clients = set(e.get("client_id") for e in all_events)

    return {
        "authentication": "ACTIVE",
        "rbac": "ENABLED",
        "differential_privacy": "ENABLED",
        "secure_aggregation": "ENABLED",
        "raw_data_shared": False,
        "anomaly_detection": "ACTIVE",
        "total_security_events": len(all_events),
        "suspicious_clients_detected": len(suspicious_clients),
        "note": "Simulated Federated Healthcare Environment. For Educational and Research Purposes Only.",
    }


@router.get("/events")
async def get_security_events(current_user: dict = Depends(require_researcher_or_admin)):
    server = get_federated_server()
    sessions = server.get_all_sessions()
    all_events = []
    for s in sessions:
        events = s.get("security_events", [])
        for e in events:
            e["session_id"] = s["session_id"]
        all_events.extend(events)

    # Add hospital name
    cm = get_client_manager()
    for e in all_events:
        cid = e.get("client_id")
        if cid is not None:
            client = cm.get_client(cid)
            e["hospital_name"] = client.hospital_name if client else f"Client {cid}"

    return {
        "events": sorted(all_events, key=lambda x: x.get("timestamp", ""), reverse=True),
        "total": len(all_events),
    }


@router.get("/clients")
async def get_client_security(current_user: dict = Depends(require_any_role)):
    cm = get_client_manager()
    clients = cm.get_all_clients()
    security_view = []
    for c in clients:
        security_view.append({
            "client_id": c["client_id"],
            "hospital_name": c["hospital_name"],
            "anomaly_status": c["anomaly_status"],
            "anomaly_score": c["anomaly_score"],
            "privacy_enabled": c["privacy_enabled"],
            "is_malicious_simulation": c.get("is_malicious_simulation", False),
        })
    return {"clients": security_view}
