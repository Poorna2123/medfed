"""
MedFed Federated Learning Client
Represents a simulated hospital client in the federated network.
Each client trains locally on its private dataset partition.
"""
import logging
import time
from typing import List, Optional, Tuple

import numpy as np
import torch
from torch.utils.data import DataLoader, TensorDataset

from app.models.tabular_model import TabularMLP, TabularTrainer
from app.models.image_model import XRayResNet, XRayTrainer
from app.privacy.differential_privacy import (
    DifferentialPrivacyConfig,
    apply_dp_to_update,
    PrivacyAccountant,
)
from app.federated.fedprox import FedProxLoss
from app.config import settings

logger = logging.getLogger(__name__)


class FederatedClient:
    """
    Simulated hospital federated learning client.
    Holds local private data, trains local model, produces protected updates.
    
    NOTE: This is a SIMULATION. In a real deployment each client
    would run in a separate process/machine and local data would never leave.
    """

    def __init__(
        self,
        client_id: int,
        hospital_name: str,
        dataset_type: str,  # 'tabular' | 'image'
        dp_config: Optional[DifferentialPrivacyConfig] = None,
        use_fedprox: bool = False,
        fedprox_mu: float = 0.01,
        is_malicious: bool = False,
        malicious_scale: float = 10.0,
    ):
        self.client_id = client_id
        self.hospital_name = hospital_name
        self.dataset_type = dataset_type
        self.dp_config = dp_config or DifferentialPrivacyConfig(enabled=False)
        self.use_fedprox = use_fedprox
        self.fedprox_mu = fedprox_mu
        self.is_malicious = is_malicious
        self.malicious_scale = malicious_scale

        # Local data (set via set_tabular_data or set_image_loader)
        self._X_train: Optional[np.ndarray] = None
        self._y_train: Optional[np.ndarray] = None
        self._X_val: Optional[np.ndarray] = None
        self._y_val: Optional[np.ndarray] = None
        self._train_loader: Optional[DataLoader] = None
        self._val_loader: Optional[DataLoader] = None

        # Model & trainer (set when global model received)
        self._model = None
        self._trainer = None

        # Metrics
        self.last_train_metrics: dict = {}
        self.last_eval_metrics: dict = {}
        self.communication_bytes: int = 0

    def set_tabular_data(
        self,
        X_train: np.ndarray, y_train: np.ndarray,
        X_val: Optional[np.ndarray] = None, y_val: Optional[np.ndarray] = None,
    ):
        self._X_train = X_train
        self._y_train = y_train
        self._X_val = X_val
        self._y_val = y_val

    def set_image_loaders(self, train_loader: DataLoader, val_loader: DataLoader):
        self._train_loader = train_loader
        self._val_loader = val_loader

    def set_global_model(self, model):
        """Receive global model — make a local copy."""
        self._model = model

    def get_num_samples(self) -> int:
        if self._X_train is not None:
            return len(self._X_train)
        if self._train_loader is not None:
            return len(self._train_loader.dataset)
        return 0

    def train_round(
        self,
        global_params: List[np.ndarray],
        round_num: int,
        local_epochs: int,
        learning_rate: float,
        batch_size: int,
    ) -> Tuple[List[np.ndarray], dict]:
        """
        Perform one federated round of local training.
        Returns (protected_update, round_metrics).
        """
        t_start = time.time()

        if self._model is None:
            raise RuntimeError(f"Client {self.client_id}: model not set")

        # Set global parameters
        self._model.set_parameters(global_params)
        initial_params = [p.copy() for p in global_params]

        # Create trainer
        if self.dataset_type == "tabular":
            trainer = TabularTrainer(
                self._model, learning_rate=learning_rate, batch_size=batch_size
            )
            if self.use_fedprox:
                prox_criterion = FedProxLoss(trainer.criterion, mu=self.fedprox_mu)
                prox_criterion.set_global_params(global_params)
                trainer.criterion = prox_criterion
            train_history = trainer.train(self._X_train, self._y_train, epochs=local_epochs)
            eval_metrics = {}
            if self._X_val is not None and len(self._X_val) > 0:
                eval_metrics = trainer.evaluate(self._X_val, self._y_val)

        elif self.dataset_type == "image":
            trainer = XRayTrainer(self._model, learning_rate=learning_rate)
            train_history = trainer.train(self._train_loader, epochs=local_epochs)
            eval_metrics = {}
            if self._val_loader is not None:
                eval_metrics = trainer.evaluate(self._val_loader)

        else:
            raise ValueError(f"Unknown dataset_type: {self.dataset_type}")

        # After local training, get the full updated parameters
        # FedAvg aggregates full parameter vectors (not deltas)
        updated_params = self._model.get_parameters()

        # For DP and anomaly detection, compute delta for norm measurement
        delta = [u - g for u, g in zip(updated_params, initial_params)]

        # Estimate communication bytes
        flat_size = sum(p.size for p in updated_params)
        self.communication_bytes += flat_size * 4  # float32

        # Apply Differential Privacy to the delta, then reconstruct full params
        privacy_info = {"enabled": False}
        if self.dp_config.enabled:
            noised_delta, privacy_info = apply_dp_to_update(delta, self.dp_config)
            # Reconstruct full params from noised delta
            update = [g + d for g, d in zip(initial_params, noised_delta)]
        else:
            update = updated_params

        # Simulate malicious client (send scaled-away params)
        if self.is_malicious:
            logger.warning(
                f"[SIMULATION] Client {self.client_id} ({self.hospital_name}) "
                "injecting malicious update"
            )
            update = [p * self.malicious_scale for p in update]
            privacy_info["is_malicious_simulation"] = True

        t_end = time.time()

        self.last_train_metrics = {
            "loss": float(train_history["loss"][-1]) if train_history["loss"] else 0.0,
            "accuracy": float(train_history["accuracy"][-1]) if train_history["accuracy"] else 0.0,
        }
        self.last_eval_metrics = eval_metrics

        round_metrics = {
            "client_id": self.client_id,
            "hospital_name": self.hospital_name,
            "round_num": round_num,
            "num_samples": self.get_num_samples(),
            "local_loss": self.last_train_metrics["loss"],
            "local_accuracy": self.last_train_metrics["accuracy"],
            "eval_metrics": eval_metrics,
            "privacy_info": privacy_info,
            "training_time_sec": round(t_end - t_start, 2),
            "communication_bytes": self.communication_bytes,
            "is_malicious_simulation": self.is_malicious,
        }

        return update, round_metrics
