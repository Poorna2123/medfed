from pydantic import BaseModel, Field
from typing import Optional


class TrainingStartRequest(BaseModel):
    dataset_type: str = Field("tabular", pattern="^(tabular|image)$")
    strategy: str = Field("fedavg", pattern="^(fedavg|fedprox)$")
    num_clients: int = Field(3, ge=1, le=10)
    num_rounds: int = Field(10, ge=1, le=50)
    local_epochs: int = Field(2, ge=1, le=20)
    batch_size: int = Field(32, ge=8, le=256)
    learning_rate: float = Field(0.001, ge=1e-5, le=0.1)
    dp_enabled: bool = False         # off by default for stable training
    dp_noise_multiplier: float = Field(1.0, ge=0.01, le=10.0)
    dp_max_grad_norm: float = Field(10.0, ge=0.1, le=100.0)
    dp_delta: float = Field(1e-5, ge=1e-8, le=0.1)
    secure_aggregation: bool = True
    anomaly_detection: bool = True
    fedprox_mu: float = Field(0.01, ge=0.0, le=1.0)
    simulate_malicious: bool = False
    malicious_client_id: int = Field(2, ge=0, le=9)
    partition_strategy: str = Field("dirichlet", pattern="^(iid|dirichlet|quantity_skew)$")


class TrainingStopRequest(BaseModel):
    session_id: str
