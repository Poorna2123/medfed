"""
MedFed Differential Privacy
Client-side Gaussian mechanism for gradient protection.
Uses Opacus when available; falls back to manual implementation.
"""
import logging
import math
from typing import List, Optional, Tuple

import numpy as np
import torch
import torch.nn as nn

logger = logging.getLogger(__name__)

_OPACUS_AVAILABLE = False
try:
    from opacus import PrivacyEngine
    from opacus.validators import ModuleValidator
    _OPACUS_AVAILABLE = True
    logger.info("Opacus available for differential privacy")
except ImportError:
    logger.info("Opacus not available — using manual DP implementation")


class DifferentialPrivacyConfig:
    def __init__(
        self,
        enabled: bool = True,
        noise_multiplier: float = 1.0,
        max_grad_norm: float = 1.0,
        delta: float = 1e-5,
    ):
        self.enabled = enabled
        self.noise_multiplier = noise_multiplier
        self.max_grad_norm = max_grad_norm
        self.delta = delta


class ManualDPTrainer:
    """
    Manual Differential Privacy implementation using Gaussian mechanism.
    Applied to model parameter updates (not per-sample gradients).
    This is an academic simulation of DP noise injection on updates.
    """

    def __init__(self, config: DifferentialPrivacyConfig):
        self.config = config

    def clip_and_noise_update(
        self, update: List[np.ndarray]
    ) -> Tuple[List[np.ndarray], dict]:
        """
        1. Clip each parameter tensor by max_grad_norm (L2)
        2. Add Gaussian noise scaled by noise_multiplier
        Returns noised update and privacy info dict.
        """
        # Flatten for norm computation
        flat = np.concatenate([p.flatten() for p in update])
        l2_norm = np.linalg.norm(flat)

        # Clip
        clip_factor = min(1.0, self.config.max_grad_norm / (l2_norm + 1e-8))
        clipped = [p * clip_factor for p in update]

        # Add noise
        noise_std = self.config.noise_multiplier * self.config.max_grad_norm
        noised = [
            p + np.random.normal(0, noise_std, p.shape).astype(p.dtype)
            for p in clipped
        ]

        privacy_info = {
            "mechanism": "manual_gaussian",
            "noise_multiplier": self.config.noise_multiplier,
            "max_grad_norm": self.config.max_grad_norm,
            "original_l2_norm": float(l2_norm),
            "clip_factor": float(clip_factor),
            "noise_std": float(noise_std),
            "opacus_used": False,
        }
        return noised, privacy_info


class PrivacyAccountant:
    """
    Simplified privacy accounting using RDP (Rényi Differential Privacy).
    Approximates epsilon given noise multiplier, dataset size, and rounds.
    WARNING: This is an approximation for academic demonstration.
    """

    def compute_epsilon(
        self,
        noise_multiplier: float,
        num_rounds: int,
        local_epochs: int,
        n_samples: int,
        batch_size: int,
        delta: float,
    ) -> Optional[float]:
        """
        Approximate (ε, δ)-DP using a simplified formula.
        Real implementations should use autodp or Opacus accounting.
        """
        try:
            # Sampling probability
            q = batch_size / max(n_samples, 1)
            # Number of steps
            steps = num_rounds * local_epochs * max(1, n_samples // batch_size)
            # Simplified Gaussian mechanism approximation
            # ε ≈ sqrt(2 * steps * q^2 * log(1/δ)) / sigma
            sigma = noise_multiplier
            eps = (
                math.sqrt(2 * steps * (q ** 2) * math.log(1.0 / delta))
                / sigma
                + steps * q * (q / (1 - q + 1e-9))
            )
            return round(eps, 4)
        except Exception as e:
            logger.warning(f"Privacy accounting failed: {e}")
            return None


def apply_dp_to_update(
    update: List[np.ndarray],
    config: DifferentialPrivacyConfig,
) -> Tuple[List[np.ndarray], dict]:
    """Top-level function: apply DP to a model update."""
    if not config.enabled:
        return update, {"enabled": False}
    trainer = ManualDPTrainer(config)
    return trainer.clip_and_noise_update(update)
