"""
MedFed Privacy Metrics Collection
"""
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class PrivacyMetrics:
    def __init__(self):
        self.sessions: dict = {}

    def record(
        self,
        session_id: str,
        client_id: int,
        round_num: int,
        noise_multiplier: float,
        max_grad_norm: float,
        delta: float,
        epsilon: Optional[float],
        original_norm: float,
        clip_factor: float,
    ):
        if session_id not in self.sessions:
            self.sessions[session_id] = []
        self.sessions[session_id].append({
            "client_id": client_id,
            "round": round_num,
            "noise_multiplier": noise_multiplier,
            "max_grad_norm": max_grad_norm,
            "delta": delta,
            "epsilon": epsilon,
            "original_norm": original_norm,
            "clip_factor": clip_factor,
        })

    def get_session_summary(self, session_id: str) -> dict:
        records = self.sessions.get(session_id, [])
        if not records:
            return {"dp_enabled": False}
        epsilons = [r["epsilon"] for r in records if r["epsilon"] is not None]
        return {
            "dp_enabled": True,
            "total_records": len(records),
            "noise_multiplier": records[-1]["noise_multiplier"],
            "max_grad_norm": records[-1]["max_grad_norm"],
            "delta": records[-1]["delta"],
            "latest_epsilon": epsilons[-1] if epsilons else None,
            "max_epsilon": max(epsilons) if epsilons else None,
        }


_privacy_metrics = PrivacyMetrics()


def get_privacy_metrics() -> PrivacyMetrics:
    return _privacy_metrics
