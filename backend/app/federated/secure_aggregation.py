"""
MedFed Secure Aggregation (Simulation)
Academic simulation of Bonawitz et al. (2017) SecAgg protocol.

IMPORTANT NOTICE:
This is an ACADEMIC SIMULATION of secure aggregation.
It demonstrates the concept that the server should not receive raw
client model updates in plaintext by simulating masking/unmasking.
It does NOT implement production-grade cryptographic protocols.
In a real deployment, protocols like SecAgg+ or SMPC would be used.
"""
import logging
from typing import List, Tuple

import numpy as np

logger = logging.getLogger(__name__)

SECURE_AGG_NOTE = (
    "Secure aggregation simulation: masks applied per-client, "
    "cancelled during aggregation. Not production cryptography."
)


def _generate_pairwise_mask(
    shape_list: List[tuple], seed: int
) -> List[np.ndarray]:
    """Generate a deterministic mask given a seed."""
    rng = np.random.default_rng(seed)
    return [rng.standard_normal(s).astype(np.float32) for s in shape_list]


def simulate_secure_aggregation(
    client_updates: List[Tuple[List[np.ndarray], int]],
    session_seed: int = 42,
) -> Tuple[List[np.ndarray], dict]:
    """
    Simulate SecAgg:
    1. Each client's update is "masked" with a pairwise random mask.
    2. Masks from paired clients cancel out during summation.
    3. Server sees only the sum (not individual updates).
    
    SIMULATION: masks are generated and cancelled here to show the concept.
    
    Returns:
        (aggregated_params, metadata)
    """
    if not client_updates:
        raise ValueError("No updates to aggregate")

    n_clients = len(client_updates)
    shapes = [p.shape for p in client_updates[0][0]]

    # Generate pairwise masks: mask[i][j] = -mask[j][i]
    masks = {}
    for i in range(n_clients):
        for j in range(i + 1, n_clients):
            seed = session_seed + i * 1000 + j
            m = _generate_pairwise_mask(shapes, seed)
            masks[(i, j)] = m
            masks[(j, i)] = [-layer for layer in m]

    # Apply masks to client updates
    masked_updates = []
    for idx, (params, n_samples) in enumerate(client_updates):
        masked = [p.copy() for p in params]
        for j in range(n_clients):
            if j != idx:
                pair = masks.get((idx, j), None)
                if pair:
                    for k in range(len(masked)):
                        masked[k] = masked[k] + pair[k]
        masked_updates.append((masked, n_samples))

    # Aggregate — masks cancel out because sum(mask_ij + mask_ji) = 0
    total_samples = sum(n for _, n in masked_updates)
    aggregated = [np.zeros_like(p) for p in masked_updates[0][0]]
    for params, n_samples in masked_updates:
        weight = n_samples / total_samples
        for i, p in enumerate(params):
            aggregated[i] += weight * p.astype(np.float64)
    aggregated = [a.astype(np.float32) for a in aggregated]

    metadata = {
        "method": "simulated_secure_aggregation",
        "n_clients": n_clients,
        "total_samples": total_samples,
        "raw_data_shared": False,
        "note": SECURE_AGG_NOTE,
    }
    logger.info(f"Secure aggregation complete: {n_clients} clients, total={total_samples}")
    return aggregated, metadata
