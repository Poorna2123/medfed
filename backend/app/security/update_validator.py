"""
MedFed Update Validator
Validates client updates before aggregation.
"""
import logging
from typing import List, Optional, Tuple

import numpy as np

logger = logging.getLogger(__name__)


class UpdateValidationResult:
    def __init__(self, valid: bool, reason: str, client_id: int):
        self.valid = valid
        self.reason = reason
        self.client_id = client_id

    def to_dict(self) -> dict:
        return {
            "valid": self.valid,
            "reason": self.reason,
            "client_id": self.client_id,
        }


class UpdateValidator:
    """
    Validates federated client updates before aggregation.
    Checks:
    - NaN/Inf values
    - Update norm bounds
    - Parameter shape consistency
    """

    def __init__(self, max_norm: float = 100.0, min_norm: float = 1e-6):
        self.max_norm = max_norm
        self.min_norm = min_norm
        self.reference_shapes: Optional[List[tuple]] = None

    def set_reference_shapes(self, params: List[np.ndarray]):
        self.reference_shapes = [p.shape for p in params]

    def validate(
        self, update: List[np.ndarray], client_id: int
    ) -> UpdateValidationResult:
        # Check shapes match
        if self.reference_shapes is not None:
            if len(update) != len(self.reference_shapes):
                return UpdateValidationResult(False, "shape_mismatch_length", client_id)
            for i, (p, ref_shape) in enumerate(zip(update, self.reference_shapes)):
                if p.shape != ref_shape:
                    return UpdateValidationResult(
                        False, f"shape_mismatch_layer_{i}", client_id
                    )

        # Check for NaN/Inf
        for i, p in enumerate(update):
            if not np.isfinite(p).all():
                return UpdateValidationResult(False, f"nan_inf_layer_{i}", client_id)

        # Check norm bounds
        flat = np.concatenate([p.flatten() for p in update])
        norm = float(np.linalg.norm(flat))
        if norm < self.min_norm:
            return UpdateValidationResult(False, f"update_norm_too_small_{norm:.6f}", client_id)
        if norm > self.max_norm:
            return UpdateValidationResult(False, f"update_norm_too_large_{norm:.2f}", client_id)

        return UpdateValidationResult(True, "valid", client_id)
