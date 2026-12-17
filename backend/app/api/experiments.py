"""
MedFed Experiments API
"""
import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.auth.dependencies import require_researcher_or_admin, require_any_role
from app.federated.server import get_federated_server, TrainingConfig

router = APIRouter(prefix="/api/experiments", tags=["experiments"])


class ExperimentRequest(BaseModel):
    name: str
    experiment_type: str  # fedavg_vs_fedprox | dp_comparison | malicious_client | client_scaling
    dataset_type: str = "tabular"
    num_rounds: int = 5
    num_clients: int = 3
    local_epochs: int = 2
    batch_size: int = 32
    learning_rate: float = 0.001


# In-memory experiment results store (would use MongoDB in production)
_experiment_results = []


@router.post("/run")
async def run_experiment(
    req: ExperimentRequest,
    current_user: dict = Depends(require_researcher_or_admin),
):
    server = get_federated_server()
    experiment_id = str(uuid.uuid4())
    sessions_started = []

    base_config = {
        "dataset_type": req.dataset_type,
        "num_rounds": req.num_rounds,
        "num_clients": req.num_clients,
        "local_epochs": req.local_epochs,
        "batch_size": req.batch_size,
        "learning_rate": req.learning_rate,
        "secure_aggregation": True,
        "anomaly_detection": True,
    }

    if req.experiment_type == "fedavg_vs_fedprox":
        for strategy in ["fedavg", "fedprox"]:
            cfg = TrainingConfig(**{**base_config, "strategy": strategy, "dp_enabled": False})
            session = await server.start_training(cfg)
            sessions_started.append({"strategy": strategy, "session_id": session.session_id})

    elif req.experiment_type == "dp_comparison":
        for dp_enabled in [False, True]:
            cfg = TrainingConfig(**{**base_config, "strategy": "fedavg", "dp_enabled": dp_enabled})
            session = await server.start_training(cfg)
            sessions_started.append({"dp_enabled": dp_enabled, "session_id": session.session_id})

    elif req.experiment_type == "malicious_client":
        for malicious in [False, True]:
            cfg = TrainingConfig(**{
                **base_config,
                "strategy": "fedavg",
                "dp_enabled": True,
                "simulate_malicious": malicious,
                "malicious_client_id": 2,
            })
            session = await server.start_training(cfg)
            sessions_started.append({"simulate_malicious": malicious, "session_id": session.session_id})

    elif req.experiment_type == "client_scaling":
        for n_clients in [3, min(5, req.num_clients + 2)]:
            cfg = TrainingConfig(**{**base_config, "num_clients": n_clients, "strategy": "fedavg", "dp_enabled": True})
            session = await server.start_training(cfg)
            sessions_started.append({"num_clients": n_clients, "session_id": session.session_id})

    else:
        raise HTTPException(status_code=400, detail=f"Unknown experiment type: {req.experiment_type}")

    experiment_record = {
        "experiment_id": experiment_id,
        "name": req.name,
        "experiment_type": req.experiment_type,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "created_by": current_user.get("email"),
        "status": "running",
        "sessions": sessions_started,
        "config": req.model_dump(),
    }
    _experiment_results.append(experiment_record)

    return {
        "experiment_id": experiment_id,
        "message": "Experiment started",
        "sessions": sessions_started,
    }


@router.get("")
async def list_experiments(current_user: dict = Depends(require_any_role)):
    server = get_federated_server()
    enriched = []
    for exp in _experiment_results:
        exp_copy = exp.copy()
        for s in exp_copy.get("sessions", []):
            session = server.get_session(s["session_id"])
            if session:
                s["status"] = session.status
                s["current_round"] = session.current_round
        enriched.append(exp_copy)
    return {"experiments": enriched, "total": len(enriched)}


@router.get("/{experiment_id}")
async def get_experiment(experiment_id: str, current_user: dict = Depends(require_any_role)):
    server = get_federated_server()
    exp = next((e for e in _experiment_results if e["experiment_id"] == experiment_id), None)
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")

    # Attach session results
    detailed_sessions = []
    for s in exp.get("sessions", []):
        session = server.get_session(s["session_id"])
        if session:
            detailed_sessions.append({
                **s,
                "status": session.status,
                "round_metrics": session.round_metrics,
                "security_events": session.security_events,
            })
        else:
            detailed_sessions.append(s)

    return {**exp, "detailed_sessions": detailed_sessions}
