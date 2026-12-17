"""
MedFed FedAvg Implementation
Federated Averaging (McMahan et al. 2017)
Aggregates weighted average of client model parameters.
"""
import logging
from typing import List, Tuple

import numpy as np

logger = logging.getLogger(__name__)


def fedavg_aggregate(
    client_updates: List[Tuple[List[np.ndarray], int]]
) -> List[np.ndarray]:
    """
    FedAvg weighted aggregation.
    
    Args:
        client_updates: list of (params, num_samples) tuples
        
    Returns:
        Aggregated global parameters
    """
    if not client_updates:
        raise ValueError("No client updates to aggregate")

    total_samples = sum(n for _, n in client_updates)
    if total_samples == 0:
        raise ValueError("Total samples is zero")

    # Initialize with zeros matching first client's parameter shapes
    reference_params = client_updates[0][0]
    aggregated = [np.zeros_like(p) for p in reference_params]

    for params, n_samples in client_updates:
        weight = n_samples / total_samples
        for i, p in enumerate(params):
            aggregated[i] += weight * p.astype(np.float64)

    aggregated = [a.astype(np.float32) for a in aggregated]
    logger.debug(f"FedAvg: aggregated {len(client_updates)} clients, total_samples={total_samples}")
    return aggregated


def fedavg_aggregate_equal(client_params: List[List[np.ndarray]]) -> List[np.ndarray]:
    """FedAvg with equal weighting (for experiments)."""
    updates = [(p, 1) for p in client_params]
    return fedavg_aggregate(updates)
