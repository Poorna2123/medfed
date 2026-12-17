"""
MedFed Chest X-Ray Image Model
- Lightweight CNN for fast CPU-based federated training
- ResNet18 (frozen backbone) for inference/prediction
"""
import logging
from typing import List, Optional, Tuple

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score,
    f1_score, roc_auc_score, confusion_matrix,
)

logger = logging.getLogger(__name__)
CLASSES = ["NORMAL", "PNEUMONIA"]


class LightweightXRayCNN(nn.Module):
    """
    Small 4-block CNN optimised for CPU federated training.
    Input: 3 × 64 × 64  (resized from original X-ray)
    Much faster than full ResNet18 on CPU while still learning meaningful features.
    """

    def __init__(self, num_classes: int = 2):
        super().__init__()
        self.features = nn.Sequential(
            # Block 1: 64 → 32
            nn.Conv2d(3, 16, 3, padding=1), nn.BatchNorm2d(16), nn.ReLU(),
            nn.MaxPool2d(2),
            # Block 2: 32 → 16
            nn.Conv2d(16, 32, 3, padding=1), nn.BatchNorm2d(32), nn.ReLU(),
            nn.MaxPool2d(2),
            # Block 3: 16 → 8
            nn.Conv2d(32, 64, 3, padding=1), nn.BatchNorm2d(64), nn.ReLU(),
            nn.MaxPool2d(2),
            # Block 4: 8 → 4
            nn.Conv2d(64, 64, 3, padding=1), nn.BatchNorm2d(64), nn.ReLU(),
            nn.MaxPool2d(2),
        )
        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Linear(64 * 4 * 4, 128),
            nn.ReLU(),
            nn.Dropout(0.4),
            nn.Linear(128, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.classifier(self.features(x))

    def get_parameters(self) -> List[np.ndarray]:
        return [p.cpu().detach().numpy() for p in self.parameters()]

    def set_parameters(self, params: List[np.ndarray]):
        with torch.no_grad():
            for p, v in zip(self.parameters(), params):
                p.copy_(torch.tensor(v, dtype=p.dtype))


# Keep ResNet for inference (frozen backbone → fast single-image prediction)
class XRayResNet(nn.Module):
    """ResNet18 with frozen backbone — used for prediction only."""

    def __init__(self, num_classes: int = 2, freeze_backbone: bool = True):
        super().__init__()
        from torchvision import models
        self.backbone = models.resnet18(weights=models.ResNet18_Weights.IMAGENET1K_V1)

        # Freeze all backbone layers; only train the head
        for p in self.backbone.parameters():
            p.requires_grad = False

        in_features = self.backbone.fc.in_features
        self.backbone.fc = nn.Sequential(
            nn.Linear(in_features, 128),
            nn.ReLU(),
            nn.Dropout(0.5),
            nn.Linear(128, num_classes),
        )
        # Unfreeze the new head
        for p in self.backbone.fc.parameters():
            p.requires_grad = True

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.backbone(x)

    def get_parameters(self) -> List[np.ndarray]:
        return [p.cpu().detach().numpy() for p in self.parameters()]

    def set_parameters(self, params: List[np.ndarray]):
        with torch.no_grad():
            for p, v in zip(self.parameters(), params):
                p.copy_(torch.tensor(v, dtype=p.dtype))

    def predict_image(self, img_tensor: torch.Tensor) -> dict:
        """Run inference on a single preprocessed image tensor (C, H, W)."""
        device = next(self.parameters()).device
        self.eval()
        with torch.no_grad():
            t = img_tensor.unsqueeze(0).to(device)
            logits = self(t)
            probs = torch.softmax(logits, dim=1)[0]
            pred_idx = int(probs.argmax().item())
            return {
                "prediction": CLASSES[pred_idx],
                "predicted_class": pred_idx,
                "probability_normal": float(probs[0].item()),
                "probability_pneumonia": float(probs[1].item()),
                "confidence": float(probs.max().item()),
                "disclaimer": "AI prediction for educational and research purposes only. Not a medical diagnosis.",
            }


class XRayTrainer:
    """Trainer that works with both LightweightXRayCNN and XRayResNet."""

    def __init__(
        self,
        model,
        learning_rate: float = 1e-3,
        device: Optional[str] = None,
    ):
        self.model = model
        self.lr = learning_rate
        self.device = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
        self.model.to(self.device)
        self.criterion = nn.CrossEntropyLoss()
        self.optimizer = optim.Adam(
            filter(lambda p: p.requires_grad, self.model.parameters()),
            lr=self.lr, weight_decay=1e-4,
        )

    def train_epoch(self, loader: DataLoader) -> Tuple[float, float]:
        self.model.train()
        total_loss, correct, total = 0.0, 0, 0
        for imgs, labels in loader:
            imgs, labels = imgs.to(self.device), labels.to(self.device)
            self.optimizer.zero_grad()
            logits = self.model(imgs)
            loss = self.criterion(logits, labels)
            loss.backward()
            self.optimizer.step()
            total_loss += loss.item() * len(labels)
            preds = logits.argmax(dim=1)
            correct += (preds == labels).sum().item()
            total += len(labels)
        return total_loss / max(total, 1), correct / max(total, 1)

    def train(self, loader: DataLoader, epochs: int = 1) -> dict:
        history = {"loss": [], "accuracy": []}
        for epoch in range(epochs):
            loss, acc = self.train_epoch(loader)
            history["loss"].append(loss)
            history["accuracy"].append(acc)
            logger.debug(f"  Epoch {epoch+1}/{epochs}: loss={loss:.4f}, acc={acc:.4f}")
        return history

    def evaluate(self, loader: DataLoader) -> dict:
        self.model.eval()
        all_preds, all_probs, all_labels = [], [], []
        total_loss = 0.0
        with torch.no_grad():
            for imgs, labels in loader:
                imgs, labels = imgs.to(self.device), labels.to(self.device)
                logits = self.model(imgs)
                loss = self.criterion(logits, labels)
                total_loss += loss.item() * len(labels)
                probs = torch.softmax(logits, dim=1)
                preds = probs.argmax(dim=1)
                all_preds.extend(preds.cpu().numpy())
                all_probs.extend(probs[:, 1].cpu().numpy())
                all_labels.extend(labels.cpu().numpy())

        y_pred = np.array(all_preds)
        y_prob = np.array(all_probs)
        y_true = np.array(all_labels)

        metrics = {
            "loss": total_loss / max(len(y_true), 1),
            "accuracy": float(accuracy_score(y_true, y_pred)) if len(y_true) > 0 else 0.0,
            "precision": float(precision_score(y_true, y_pred, zero_division=0)),
            "recall": float(recall_score(y_true, y_pred, zero_division=0)),
            "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        }
        try:
            metrics["roc_auc"] = float(roc_auc_score(y_true, y_prob))
        except Exception:
            metrics["roc_auc"] = None
        try:
            metrics["confusion_matrix"] = confusion_matrix(y_true, y_pred).tolist()
        except Exception:
            metrics["confusion_matrix"] = []
        return metrics

    def predict_image(self, img_tensor: torch.Tensor) -> dict:
        """Inference on a single image tensor."""
        self.model.eval()
        with torch.no_grad():
            t = img_tensor.unsqueeze(0).to(self.device)
            logits = self.model(t)
            probs = torch.softmax(logits, dim=1)[0]
            pred_idx = int(probs.argmax().item())
            return {
                "prediction": CLASSES[pred_idx],
                "predicted_class": pred_idx,
                "probability_normal": float(probs[0].item()),
                "probability_pneumonia": float(probs[1].item()),
                "confidence": float(probs.max().item()),
                "disclaimer": "AI prediction for educational and research purposes only. Not a medical diagnosis.",
            }


def create_image_model(freeze_backbone: bool = True) -> LightweightXRayCNN:
    """Returns the lightweight CNN for federated training."""
    return LightweightXRayCNN(num_classes=2)


def create_resnet_model() -> XRayResNet:
    """Returns ResNet18 (frozen backbone) for high-quality inference."""
    return XRayResNet(num_classes=2, freeze_backbone=True)
