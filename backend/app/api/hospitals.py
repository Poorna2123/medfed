"""
MedFed Hospitals API
Enriches hospital cards with data from the latest completed training session.
"""
from fastapi import APIRouter, Depends, HTTPException
from app.auth.dependencies import require_any_role
from app.federated.client_manager import get_client_manager
from app.federated.server import get_federated_server
from app.config import settings

router = APIRouter(prefix="/api/hospitals", tags=["hospitals"])


def _enrich_from_sessions(hospitals: list) -> list:
    """
    Pull the most recent completed/training session and back-fill
    client-level metrics so the Hospitals page is populated even
    between training runs.
    """
    server = get_federated_server()
    sessions = server.get_all_sessions()

    # Pick the best session to draw data from
    completed = [s for s in sessions if s["status"] in ("completed", "training")]
    if not completed:
        return hospitals

    latest = completed[-1]
    client_metrics = latest.get("client_metrics", [])
    security_events = latest.get("security_events", [])

    if not client_metrics:
        return hospitals

    # Build per-client aggregated stats from ALL rounds in the session
    per_client: dict = {}
    for cm in client_metrics:
        cid = cm.get("client_id")
        if cid is None:
            continue
        if cid not in per_client:
            per_client[cid] = {
                "rounds": [],
                "num_samples": cm.get("num_samples", 0),
                "hospital_name": cm.get("hospital_name", f"Hospital {cid}"),
                "communication_bytes": 0,
                "is_malicious_simulation": cm.get("is_malicious_simulation", False),
                "privacy_info": cm.get("privacy_info", {}),
            }
        per_client[cid]["rounds"].append({
            "round_num": cm.get("round_num", 0),
            "local_accuracy": cm.get("local_accuracy"),
            "local_loss": cm.get("local_loss"),
            "anomaly_score": cm.get("anomaly_score", 0.0),
            "is_anomalous": cm.get("is_anomalous", False),
        })
        per_client[cid]["communication_bytes"] += cm.get("communication_bytes", 0)
        per_client[cid]["num_samples"] = max(
            per_client[cid]["num_samples"], cm.get("num_samples", 0)
        )

    # Flag clients that had security events
    suspicious_ids = {e.get("client_id") for e in security_events}

    # Build a lookup of hospital_name → enriched dict
    enriched_map: dict = {}
    for cid, data in per_client.items():
        rounds = sorted(data["rounds"], key=lambda r: r["round_num"])
        last_round = rounds[-1] if rounds else {}

        name_key = data["hospital_name"]
        enriched_map[name_key] = {
            "num_samples": data["num_samples"],
            "current_round": last_round.get("round_num", len(rounds)),
            "local_accuracy": last_round.get("local_accuracy"),
            "local_loss": last_round.get("local_loss"),
            "anomaly_status": "suspicious" if (cid in suspicious_ids or last_round.get("is_anomalous")) else "normal",
            "anomaly_score": last_round.get("anomaly_score", 0.0),
            "communication_bytes": data["communication_bytes"],
            "privacy_enabled": bool(data["privacy_info"].get("enabled")),
            "is_malicious_simulation": data["is_malicious_simulation"],
            "dataset_type": latest.get("dataset_type", "tabular"),
            "status": "completed" if latest["status"] == "completed" else "online",
            "all_rounds": [
                {
                    "round": r["round_num"],
                    "accuracy": r["local_accuracy"],
                    "loss": r["local_loss"],
                }
                for r in rounds
            ],
        }

    # Merge enrichment into the base hospital list
    result = []
    for h in hospitals:
        enriched = enriched_map.get(h["hospital_name"], {})
        merged = {**h, **enriched}
        # Add last training time from session end
        if latest.get("end_time"):
            from datetime import datetime, timezone
            merged["last_training_time"] = datetime.fromtimestamp(
                latest["end_time"], tz=timezone.utc
            ).isoformat()
        result.append(merged)

    return result


@router.get("")
async def list_hospitals(current_user: dict = Depends(require_any_role)):
    cm = get_client_manager()
    hospitals = cm.get_all_clients()

    # Enrich with training history
    enriched = _enrich_from_sessions(hospitals)

    return {
        "hospitals": enriched,
        "total": len(enriched),
        "notice": "All hospitals are simulated clients for academic demonstration.",
    }


@router.get("/{client_id}")
async def get_hospital(client_id: int, current_user: dict = Depends(require_any_role)):
    cm = get_client_manager()
    client = cm.get_client(client_id)
    if not client:
        raise HTTPException(status_code=404, detail=f"Hospital client {client_id} not found")

    base = [client.to_dict()]
    enriched = _enrich_from_sessions(base)
    return enriched[0] if enriched else client.to_dict()
