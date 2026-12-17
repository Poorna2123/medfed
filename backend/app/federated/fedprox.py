"""
MedFed FedProx Implementation
Li et al. "Federated Optimization in Heterogeneous Networks" (2020)
Adds proximal term to local objective to control client drift.
"""
import logging
from typing import List, Tuple

import numpy as np
import torch
import torch.nn as nn

logger = logging.getLogger(__name__)


class FedProxLoss(nn.Module):
    """
    Proximal loss wrapper.
    Total loss = task_loss + (mu / 2) * ||w - w_global||^2
    """

    def __init__(self, base_criterion: nn.Module, mu: float = 0.01):
        super().__init__()
        self.base_criterion = base_criterion
        self.mu = mu
        self.global_params: List[torch.Tensor] = []

    def set_global_params(self, global_params: List[np.ndarray]):
        """Store the current global model parameters."""
        self.global_params = [
            torch.tensor(p, dtype=torch.float32) for p in global_params
        ]

    def forward(
        self,
        logits: torch.Tensor,
        targets: torch.Tensor,
        local_params: List[torch.Tensor],
    ) -> torch.Tensor:
        task_loss = self.base_criterion(logits, targets)

        if self.global_params and self.mu > 0:
            prox_term = torch.tensor(0.0, requires_grad=False)
            for local_p, global_p in zip(local_params, self.global_params):
                global_p = global_p.to(local_p.device)
                prox_term = prox_term + ((local_p - global_p) ** 2).sum()
            prox_term = (self.mu / 2.0) * prox_term
            return task_loss + prox_term

        return task_loss


def fedprox_aggregate(
    client_updates: List[Tuple[List[np.ndarray], int]]
) -> List[np.ndarray]:
    """
    FedProx uses same weighted aggregation as FedAvg on server side.
    The difference is in client-side training (proximal term).
    """
    from app.federated.fedavg import fedavg_aggregate
    return fedavg_aggregate(client_updates)
