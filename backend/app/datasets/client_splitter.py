"""
MedFed Hospital/Client Dataset Partitioner
Splits datasets across simulated hospital clients.
Supports IID and non-IID (Dirichlet) partitioning.
"""
import logging
from typing import List, Tuple, Optional

import numpy as np
from torch.utils.data import Dataset, Subset

logger = logging.getLogger(__name__)


class TabularClientSplit:
    """Splits tabular (X, y) across N clients."""

    def __init__(self, X: np.ndarray, y: np.ndarray, n_clients: int, strategy: str = "iid", alpha: float = 0.9, random_state: int = 42):
        self.X = X
        self.y = y
        self.n_clients = n_clients
        self.strategy = strategy
        self.alpha = alpha
        self.rng = np.random.default_rng(random_state)
        self.client_indices: List[np.ndarray] = []
        self._split()

    def _split(self):
        n = len(self.y)
        classes = np.unique(self.y)

        if self.strategy == "iid":
            perm = self.rng.permutation(n)
            self.client_indices = np.array_split(perm, self.n_clients)

        elif self.strategy == "dirichlet":
            # Non-IID: Dirichlet distribution per class
            client_idx = [[] for _ in range(self.n_clients)]
            for cls in classes:
                cls_idx = np.where(self.y == cls)[0]
                self.rng.shuffle(cls_idx)
                proportions = self.rng.dirichlet([self.alpha] * self.n_clients)
                proportions = (np.cumsum(proportions) * len(cls_idx)).astype(int)[:-1]
                splits = np.split(cls_idx, proportions)
                for i, s in enumerate(splits):
                    client_idx[i].extend(s.tolist())
            self.client_indices = [np.array(idx) for idx in client_idx]

        elif self.strategy == "quantity_skew":
            # Each client gets a different amount of data
            props = self.rng.dirichlet([1.0] * self.n_clients)
            perm = self.rng.permutation(n)
            splits = (np.cumsum(props[:-1]) * n).astype(int)
            self.client_indices = [arr for arr in np.split(perm, splits)]

        logger.info(f"Split {n} samples across {self.n_clients} clients ({self.strategy})")
        for i, idx in enumerate(self.client_indices):
            cls_counts = {int(c): int(np.sum(self.y[idx] == c)) for c in np.unique(self.y[idx])} if len(idx) > 0 else {}
            logger.info(f"  Client {i}: {len(idx)} samples, class dist: {cls_counts}")

    def get_client_data(self, client_id: int) -> Tuple[np.ndarray, np.ndarray]:
        idx = self.client_indices[client_id]
        return self.X[idx], self.y[idx]

    def get_client_stats(self, client_id: int) -> dict:
        idx = self.client_indices[client_id]
        y_client = self.y[idx]
        classes, counts = np.unique(y_client, return_counts=True)
        return {
            "client_id": client_id,
            "num_samples": int(len(idx)),
            "class_distribution": {int(c): int(n) for c, n in zip(classes, counts)},
        }


class ImageClientSplit:
    """Splits an image Dataset across N clients."""

    def __init__(self, dataset: Dataset, n_clients: int, strategy: str = "dirichlet", alpha: float = 0.5, random_state: int = 42):
        self.dataset = dataset
        self.n_clients = n_clients
        self.strategy = strategy
        self.alpha = alpha
        self.rng = np.random.default_rng(random_state)
        self.client_indices: List[List[int]] = []
        self._split()

    def _split(self):
        labels = np.array(self.dataset.labels)
        n = len(labels)
        classes = np.unique(labels)

        if self.strategy == "iid":
            perm = self.rng.permutation(n)
            self.client_indices = [arr.tolist() for arr in np.array_split(perm, self.n_clients)]

        elif self.strategy == "dirichlet":
            client_idx = [[] for _ in range(self.n_clients)]
            for cls in classes:
                cls_idx = np.where(labels == cls)[0]
                self.rng.shuffle(cls_idx)
                proportions = self.rng.dirichlet([self.alpha] * self.n_clients)
                proportions = (np.cumsum(proportions) * len(cls_idx)).astype(int)[:-1]
                splits = np.split(cls_idx, proportions)
                for i, s in enumerate(splits):
                    client_idx[i].extend(s.tolist())
            self.client_indices = client_idx

        logger.info(f"Split {n} images across {self.n_clients} clients ({self.strategy})")

    def get_client_dataset(self, client_id: int) -> Subset:
        return Subset(self.dataset, self.client_indices[client_id])

    def get_client_stats(self, client_id: int) -> dict:
        idx = self.client_indices[client_id]
        labels = np.array(self.dataset.labels)[idx]
        classes, counts = np.unique(labels, return_counts=True)
        return {
            "client_id": client_id,
            "num_samples": len(idx),
            "class_distribution": {int(c): int(n) for c, n in zip(classes, counts)},
        }
