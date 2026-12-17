from pydantic import BaseModel
from typing import Optional


class HospitalOut(BaseModel):
    client_id: int
    hospital_id: str
    hospital_name: str
    status: str
    num_samples: int
    current_round: int
    local_accuracy: Optional[float] = None
    local_loss: Optional[float] = None
    last_training_time: Optional[str] = None
    anomaly_status: str
    anomaly_score: float
    privacy_enabled: bool
    communication_bytes: int
    simulated: bool = True
    note: str = "Simulated Hospital Client"
