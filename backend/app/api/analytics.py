"""
MedFed Analytics API
"""
from fastapi import APIRouter, Depends, HTTPException

from app.auth.dependencies import require_any_role
from app.federated.server import get_federated_server

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/performance")
async def get_performance(
    session_id: str = None,
    current_user: dict = Depends(require_any_role),
):
    server = get_federated_server()
    sessions = server.get_all_sessions()

    if not sessions:
        return {"available": False, "message": "No training results. Run a federated training session."}

    if session_id:
        target = next((s for s in sessions if s["session_id"] == session_id), None)
        if not target:
            raise HTTPException(status_code=404, detail="Session not found")
    else:
        completed = [s for s in sessions if s["status"] in ("completed", "training")]
        target = completed[-1] if completed else sessions[-1]

    round_metrics = [
        r for r in target.get("round_metrics", [])
        if "global_accuracy" in r and r.get("type") != "final_test"
    ]

    final_test = next(
        (r for r in target.get("round_metrics", []) if r.get("type") == "final_test"),
        None
    )

    # Client performance aggregated per round
    client_metrics = target.get("client_metrics", [])
    per_client = {}
    for cm in client_metrics:
        cid = cm.get("client_id")
        if cid not in per_client:
            per_client[cid] = {"client_id": cid, "hospital_name": cm.get("hospital_name"), "rounds": []}
        per_client[cid]["rounds"].append({
            "round": cm.get("round_num"),
            "accuracy": cm.get("local_accuracy"),
            "loss": cm.get("local_loss"),
            "anomaly_score": cm.get("anomaly_score", 0),
        })

    # Communication overhead
    total_bytes = sum(
        cm.get("communication_bytes", 0) for cm in client_metrics
    )

    return {
        "available": True,
        "session_id": target["session_id"],
        "strategy": target.get("strategy"),
        "dataset_type": target.get("dataset_type"),
        "status": target.get("status"),
        "round_metrics": round_metrics,
        "final_test_metrics": final_test,
        "client_performance": list(per_client.values()),
        "total_communication_bytes": total_bytes,
        "dp_enabled": target.get("dp_enabled"),
        "secure_aggregation": target.get("secure_aggregation"),
    }


@router.get("/communication")
async def get_communication(current_user: dict = Depends(require_any_role)):
    server = get_federated_server()
    sessions = server.get_all_sessions()

    result = []
    for s in sessions:
        client_metrics = s.get("client_metrics", [])
        per_round = {}
        for cm in client_metrics:
            r = cm.get("round_num", 0)
            if r not in per_round:
                per_round[r] = 0
            per_round[r] += cm.get("communication_bytes", 0)
        total = sum(per_round.values())
        result.append({
            "session_id": s["session_id"],
            "strategy": s.get("strategy"),
            "per_round_bytes": [{"round": k, "bytes": v} for k, v in sorted(per_round.items())],
            "total_bytes": total,
            "status": s.get("status"),
        })

    return {"sessions": result}


@router.get("/comparison")
async def get_comparison(current_user: dict = Depends(require_any_role)):
    """Returns side-by-side FedAvg vs FedProx comparison if both exist."""
    server = get_federated_server()
    sessions = server.get_all_sessions()

    fedavg_sessions = [s for s in sessions if s.get("strategy") == "fedavg" and s.get("status") == "completed"]
    fedprox_sessions = [s for s in sessions if s.get("strategy") == "fedprox" and s.get("status") == "completed"]

    def extract_final(session):
        rounds = [
            r for r in session.get("round_metrics", [])
            if "global_accuracy" in r and r.get("type") != "final_test"
        ]
        final_test = next(
            (r for r in session.get("round_metrics", []) if r.get("type") == "final_test"), {}
        )
        if rounds:
            last = rounds[-1]
            return {
                "accuracy": last.get("global_accuracy"),
                "loss": last.get("global_loss"),
                "f1": last.get("global_f1"),
                "precision": last.get("global_precision"),
                "recall": last.get("global_recall"),
                "test_accuracy": final_test.get("test_accuracy"),
                "test_f1": final_test.get("test_f1"),
                "rounds": len(rounds),
            }
        return None

    return {
        "fedavg": extract_final(fedavg_sessions[-1]) if fedavg_sessions else None,
        "fedprox": extract_final(fedprox_sessions[-1]) if fedprox_sessions else None,
        "available": bool(fedavg_sessions or fedprox_sessions),
    }
