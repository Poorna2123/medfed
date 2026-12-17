"""
MedFed Client Manager
Tracks simulated hospital client states and metadata.
"""
import logging
from datetime import datetime, timezone
from typing import Dict, List, Optional

from app.config import settings

logger = logging.getLogger(__name__)


class HospitalClient:
    def __init__(self, client_id: int):
        self.client_id = client_id
        self.hospital_id = settings.HOSPITAL_IDS[client_id] if client_id < len(settings.HOSPITAL_IDS) else f"hospital_{client_id}"
        self.hospital_name = settings.HOSPITAL_NAMES[client_id] if client_id < len(settings.HOSPITAL_NAMES) else f"Hospital {client_id}"
        self.status = "online"
        self.num_samples = 0
        self.current_round = 0
        self.local_accuracy: Optional[float] = None
        self.local_loss: Optional[float] = None
        self.last_training_time: Optional[str] = None
        self.anomaly_status = "normal"
        self.anomaly_score = 0.0
        self.is_malicious_simulation = False
        self.privacy_enabled = False
        self.communication_bytes = 0
        self.dataset_type = "tabular"

    def update_from_metrics(self, metrics: dict):
        self.current_round = metrics.get("round_num", self.current_round)
        self.local_accuracy = metrics.get("local_accuracy")
        self.local_loss = metrics.get("local_loss")
        self.last_training_time = datetime.now(timezone.utc).isoformat()
        self.num_samples = metrics.get("num_samples", self.num_samples)
        self.communication_bytes = metrics.get("communication_bytes", self.communication_bytes)
        if metrics.get("is_anomalous"):
            self.anomaly_status = "suspicious"
            self.anomaly_score = metrics.get("anomaly_score", 0.0)
        else:
            self.anomaly_status = "normal"
        self.is_malicious_simulation = metrics.get("is_malicious_simulation", False)
        privacy_info = metrics.get("privacy_info", {})
        self.privacy_enabled = privacy_info.get("enabled", False)

    def to_dict(self) -> dict:
        return {
            "client_id": self.client_id,
            "hospital_id": self.hospital_id,
            "hospital_name": self.hospital_name,
            "status": self.status,
            "num_samples": self.num_samples,
            "current_round": self.current_round,
            "local_accuracy": self.local_accuracy,
            "local_loss": self.local_loss,
            "last_training_time": self.last_training_time,
            "anomaly_status": self.anomaly_status,
            "anomaly_score": self.anomaly_score,
            "is_malicious_simulation": self.is_malicious_simulation,
            "privacy_enabled": self.privacy_enabled,
            "communication_bytes": self.communication_bytes,
            "dataset_type": self.dataset_type,
            "simulated": True,
            "note": "Simulated Hospital Client",
        }


class ClientManager:
    def __init__(self):
        self._clients: Dict[int, HospitalClient] = {}
        self._initialize_default_clients()

    def _initialize_default_clients(self):
        for i in range(settings.NUM_CLIENTS):
            self._clients[i] = HospitalClient(i)

    def get_all_clients(self) -> List[dict]:
        return [c.to_dict() for c in self._clients.values()]

    def get_client(self, client_id: int) -> Optional[HospitalClient]:
        return self._clients.get(client_id)

    def update_from_metrics(self, client_id: int, metrics: dict):
        if client_id not in self._clients:
            self._clients[client_id] = HospitalClient(client_id)
        self._clients[client_id].update_from_metrics(metrics)

    def set_status(self, client_id: int, status: str):
        if client_id in self._clients:
            self._clients[client_id].status = status

    def reset_clients(self, n_clients: int):
        """Reset client list for new training session."""
        self._clients = {}
        for i in range(n_clients):
            self._clients[i] = HospitalClient(i)


_client_manager = ClientManager()


def get_client_manager() -> ClientManager:
    return _client_manager
