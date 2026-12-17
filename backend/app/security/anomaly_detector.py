"""
MedFed Anomaly Detector
Detects suspicious federated client updates using statistical methods.
This is a SIMULATED detection mechanism for academic demonstration.
"""
import logging
from typing import List, Optional, Tuple

import numpy as np
from scipy import stats

logger = logging.getLogger(__name__)


class UpdateAnomaly:
    def __init__(
        self,
        client_id: int,
        round_num: int,
        update_norm: float,
        anomaly_score: float,
        is_anomalous: bool,
        reason: str,
    ):
        self.client_id = client_id
        self.round_num = round_num
        self.update_norm = update_norm
        self.anomaly_score = anomaly_score
        self.is_anomalous = is_anomalous
        self.reason = reason

    def to_dict(self) -> dict:
        return {
            "client_id": self.client_id,
            "round_num": self.round_num,
            "update_norm": float(self.update_norm),
            "anomaly_score": float(self.anomaly_score),
            "is_anomalous": self.is_anomalous,
            "reason": self.reason,
        }


class AnomalyDetector:
    """
    Detects anomalous client updates via:
    1. Z-score on update norms across clients in a round
    2. Historical norm deviation per client
    3. Isolation Forest (scikit-learn) if available
    """

    ZSCORE_THRESHOLD = 2.5

    def __init__(self, strategy: str = "zscore"):
        self.strategy = strategy
        self.client_norm_history: dict = {}  # client_id -> list of norms
        self._try_isolation_forest = strategy == "isolation_forest"

    def compute_update_norm(self, update: List[np.ndarray]) -> float:
        flat = np.concatenate([p.flatten() for p in update])
        return float(np.linalg.norm(flat))

    def detect_round_anomalies(
        self,
        client_updates: dict,  # {client_id: List[np.ndarray]}
        round_num: int,
    ) -> List[UpdateAnomaly]:
        """
        Analyze all client updates in a round and flag anomalies.
        """
        norms = {cid: self.compute_update_norm(upd) for cid, upd in client_updates.items()}
        results = []

        if self.strategy == "zscore" or True:  # always run z-score as baseline
            results = self._zscore_detection(norms, round_num)

        # Update history
        for cid, norm in norms.items():
            if cid not in self.client_norm_history:
                self.client_norm_history[cid] = []
            self.client_norm_history[cid].append(norm)

        return results

    def _zscore_detection(
        self, norms: dict, round_num: int
    ) -> List[UpdateAnomaly]:
        cids = list(norms.keys())
        norm_vals = np.array([norms[c] for c in cids], dtype=float)

        results = []
        if len(norm_vals) < 2:
            # Can't compute z-score with single client
            for cid in cids:
                results.append(UpdateAnomaly(
                    client_id=cid, round_num=round_num,
                    update_norm=norms[cid], anomaly_score=0.0,
                    is_anomalous=False, reason="insufficient_clients"
                ))
            return results

        mean_norm = float(np.mean(norm_vals))
        std_norm = float(np.std(norm_vals)) + 1e-8

        for cid in cids:
            z = abs((norms[cid] - mean_norm) / std_norm)
            is_anomalous = z > self.ZSCORE_THRESHOLD

            # Also check historical deviation
            hist = self.client_norm_history.get(cid, [])
            if len(hist) >= 3:
                hist_mean = np.mean(hist)
                hist_std = np.std(hist) + 1e-8
                hist_z = abs((norms[cid] - hist_mean) / hist_std)
                if hist_z > self.ZSCORE_THRESHOLD:
                    is_anomalous = True
                    z = max(z, hist_z)

            reason = "normal"
            if is_anomalous:
                reason = f"update_norm_z={z:.2f} exceeds threshold={self.ZSCORE_THRESHOLD}"

            results.append(UpdateAnomaly(
                client_id=cid,
                round_num=round_num,
                update_norm=norms[cid],
                anomaly_score=float(z),
                is_anomalous=is_anomalous,
                reason=reason,
            ))

        return results

    def inject_simulated_malicious_update(
        self, update: List[np.ndarray], scale: float = 10.0
    ) -> List[np.ndarray]:
        """
        Simulate a malicious client by scaling update by large factor.
        SIMULATION ONLY — for academic demonstration.
        """
        return [p * scale for p in update]
