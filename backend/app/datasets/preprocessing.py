"""
MedFed Data Preprocessing Utilities
"""
import numpy as np
import pandas as pd
from typing import Tuple


def handle_class_imbalance(
    X: np.ndarray, y: np.ndarray, strategy: str = "oversample", random_state: int = 42
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Simple oversampling of the minority class.
    strategy: 'oversample' | 'none'
    """
    if strategy == "none":
        return X, y

    rng = np.random.default_rng(random_state)
    classes, counts = np.unique(y, return_counts=True)
    max_count = counts.max()
    X_parts, y_parts = [X], [y]

    for cls, cnt in zip(classes, counts):
        if cnt < max_count:
            idx = np.where(y == cls)[0]
            extra = max_count - cnt
            chosen = rng.choice(idx, size=extra, replace=True)
            X_parts.append(X[chosen])
            y_parts.append(y[chosen])

    X_balanced = np.concatenate(X_parts, axis=0)
    y_balanced = np.concatenate(y_parts, axis=0)

    # Shuffle
    perm = rng.permutation(len(X_balanced))
    return X_balanced[perm], y_balanced[perm]


def compute_class_weights(y: np.ndarray) -> np.ndarray:
    """Compute inverse-frequency class weights for loss weighting."""
    classes, counts = np.unique(y, return_counts=True)
    weights = len(y) / (len(classes) * counts)
    weight_map = dict(zip(classes, weights))
    return np.array([weight_map[c] for c in sorted(weight_map)])


def stratified_split(
    X: np.ndarray,
    y: np.ndarray,
    val_size: float = 0.15,
    test_size: float = 0.15,
    random_state: int = 42,
) -> Tuple:
    """Three-way stratified split: train / val / test."""
    from sklearn.model_selection import train_test_split

    X_tv, X_test, y_tv, y_test = train_test_split(
        X, y, test_size=test_size, stratify=y, random_state=random_state
    )
    adjusted_val = val_size / (1 - test_size)
    X_train, X_val, y_train, y_val = train_test_split(
        X_tv, y_tv, test_size=adjusted_val, stratify=y_tv, random_state=random_state
    )
    return X_train, X_val, X_test, y_train, y_val, y_test
