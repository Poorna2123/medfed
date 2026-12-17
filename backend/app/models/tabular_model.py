"""
MedFed Tabular MLP Model
PyTorch Multi-Layer Perceptron for readmission prediction.
"""
import logging
from typing import Optional, Tuple, List

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score,
    f1_score, roc_auc_score, confusion_matrix,
)

logger = logging.getLogger(__name__)


class TabularMLP(nn.Module):
    """
    MLP for binary classification of diabetes readmission.
    Input dimension is dynamic based on dataset features.
    """

    def __init__(self, input_dim: int, hidden_dims: List[int] = None, dropout: float = 0.3, num_classes: int = 2):
        super().__init__()
        if hidden_dims is None:
            hidden_dims = [256, 128, 64]

        layers = []
        prev_dim = input_dim
        for h_dim in hidden_dims:
            layers.extend([
                nn.Linear(prev_dim, h_dim),
                nn.BatchNorm1d(h_dim),
                nn.ReLU(),
                nn.Dropout(dropout),
            ])
            prev_dim = h_dim

        layers.append(nn.Linear(prev_dim, num_classes))
        self.network = nn.Sequential(*layers)
        self._init_weights()

    def _init_weights(self):
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.kaiming_normal_(m.weight, nonlinearity="relu")
                nn.init.zeros_(m.bias)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x)

    def get_parameters(self) -> List[np.ndarray]:
        """Return model parameters as list of numpy arrays (for Flower)."""
        return [p.cpu().detach().numpy() for p in self.parameters()]

    def set_parameters(self, params: List[np.ndarray]):
        """Set model parameters from list of numpy arrays (from Flower)."""
        with torch.no_grad():
            for p, new_val in zip(self.parameters(), params):
                p.copy_(torch.tensor(new_val, dtype=p.dtype))


class TabularTrainer:
    """Manages training and evaluation of TabularMLP."""

    def __init__(
        self,
        model: TabularMLP,
        learning_rate: float = 0.001,
        batch_size: int = 32,
        device: Optional[str] = None,
        class_weights: Optional[np.ndarray] = None,
    ):
        self.model = model
        self.lr = learning_rate
        self.batch_size = batch_size
        self.device = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
        self.model.to(self.device)

        weight_tensor = None
        if class_weights is not None:
            weight_tensor = torch.tensor(class_weights, dtype=torch.float32).to(self.device)

        self.criterion = nn.CrossEntropyLoss(weight=weight_tensor)
        self.optimizer = optim.Adam(self.model.parameters(), lr=self.lr, weight_decay=1e-4)

    def _make_loader(self, X: np.ndarray, y: np.ndarray, shuffle: bool = True) -> DataLoader:
        X_t = torch.tensor(X, dtype=torch.float32)
        y_t = torch.tensor(y, dtype=torch.long)
        ds = TensorDataset(X_t, y_t)
        return DataLoader(ds, batch_size=self.batch_size, shuffle=shuffle)

    def train_epoch(self, X: np.ndarray, y: np.ndarray) -> Tuple[float, float]:
        """One epoch of training. Returns (loss, accuracy)."""
        self.model.train()
        loader = self._make_loader(X, y, shuffle=True)
        total_loss, correct, total = 0.0, 0, 0

        for X_batch, y_batch in loader:
            X_batch, y_batch = X_batch.to(self.device), y_batch.to(self.device)
            self.optimizer.zero_grad()
            logits = self.model(X_batch)
            loss = self.criterion(logits, y_batch)
            loss.backward()
            self.optimizer.step()

            total_loss += loss.item() * len(y_batch)
            preds = logits.argmax(dim=1)
            correct += (preds == y_batch).sum().item()
            total += len(y_batch)

        return total_loss / total, correct / total

    def train(self, X: np.ndarray, y: np.ndarray, epochs: int = 2) -> dict:
        """Train for multiple epochs."""
        history = {"loss": [], "accuracy": []}
        for epoch in range(epochs):
            loss, acc = self.train_epoch(X, y)
            history["loss"].append(loss)
            history["accuracy"].append(acc)
            logger.debug(f"  Epoch {epoch + 1}/{epochs}: loss={loss:.4f}, acc={acc:.4f}")
        return history

    def evaluate(self, X: np.ndarray, y: np.ndarray) -> dict:
        """Evaluate model and return full metrics dict."""
        self.model.eval()
        loader = self._make_loader(X, y, shuffle=False)
        all_preds, all_probs, all_labels = [], [], []
        total_loss = 0.0

        with torch.no_grad():
            for X_batch, y_batch in loader:
                X_batch, y_batch = X_batch.to(self.device), y_batch.to(self.device)
                logits = self.model(X_batch)
                loss = self.criterion(logits, y_batch)
                total_loss += loss.item() * len(y_batch)
                probs = torch.softmax(logits, dim=1)
                preds = probs.argmax(dim=1)
                all_preds.extend(preds.cpu().numpy())
                all_probs.extend(probs[:, 1].cpu().numpy())
                all_labels.extend(y_batch.cpu().numpy())

        y_pred = np.array(all_preds)
        y_prob = np.array(all_probs)
        y_true = np.array(all_labels)

        metrics = {
            "loss": total_loss / max(len(y_true), 1),
            "accuracy": float(accuracy_score(y_true, y_pred)),
            "precision": float(precision_score(y_true, y_pred, zero_division=0)),
            "recall": float(recall_score(y_true, y_pred, zero_division=0)),
            "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        }
        try:
            metrics["roc_auc"] = float(roc_auc_score(y_true, y_prob))
        except Exception:
            metrics["roc_auc"] = None

        cm = confusion_matrix(y_true, y_pred).tolist()
        metrics["confusion_matrix"] = cm
        return metrics

    def predict_single(self, x: np.ndarray) -> dict:
        """Run inference on a single sample (shape: [1, n_features])."""
        self.model.eval()
        with torch.no_grad():
            t = torch.tensor(x, dtype=torch.float32).to(self.device)
            logits = self.model(t)
            probs = torch.softmax(logits, dim=1)[0]
            pred_class = int(probs.argmax().item())
            return {
                "prediction": "Readmitted (<30 days)" if pred_class == 1 else "Not Readmitted",
                "predicted_class": pred_class,
                "probability_readmitted": float(probs[1].item()),
                "probability_not_readmitted": float(probs[0].item()),
                "confidence": float(probs.max().item()),
            }


def create_tabular_model(n_features: int) -> TabularMLP:
    return TabularMLP(input_dim=n_features, hidden_dims=[256, 128, 64], dropout=0.3)
