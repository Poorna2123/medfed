"""
Chest X-Ray Pneumonia Dataset Loader
Kaggle: https://www.kaggle.com/datasets/paultimothymooney/chest-xray-pneumonia
"""
import logging
from pathlib import Path
from typing import Optional, Tuple

import numpy as np
from PIL import Image
import torch
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms

from app.config import settings

logger = logging.getLogger(__name__)

IMAGE_SIZE = 224      # full size for inference
TRAIN_SIZE = 64       # small size for fast CPU federated training
CLASSES = ["NORMAL", "PNEUMONIA"]
CLASS_TO_IDX = {c: i for i, c in enumerate(CLASSES)}


class XRayDataset(Dataset):
    """PyTorch Dataset for chest X-ray images."""

    def __init__(self, root_dir: Path, split: str = "train", transform=None, fast_mode: bool = False):
        self.root_dir = root_dir / split
        self.split = split
        self.transform = transform
        self.fast_mode = fast_mode
        self.samples = []
        self.labels = []
        self._load_samples()

    def _load_samples(self):
        for cls in CLASSES:
            cls_dir = self.root_dir / cls
            if not cls_dir.exists():
                logger.warning(f"Class directory not found: {cls_dir}")
                continue
            for ext in ("*.jpg", "*.jpeg", "*.png"):
                for img_path in cls_dir.glob(ext):
                    self.samples.append(img_path)
                    self.labels.append(CLASS_TO_IDX[cls])
        logger.info(f"XRay {self.split}: {len(self.samples)} images")

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        img_path = self.samples[idx]
        label = self.labels[idx]
        try:
            img = Image.open(img_path).convert("RGB")
        except Exception as e:
            logger.error(f"Error loading image {img_path}: {e}")
            img = Image.new("RGB", (IMAGE_SIZE, IMAGE_SIZE), color=(128, 128, 128))
        if self.transform:
            img = self.transform(img)
        return img, label


def get_train_transforms() -> transforms.Compose:
    """Full 224×224 transforms for inference-quality training."""
    return transforms.Compose([
        transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
        transforms.RandomHorizontalFlip(),
        transforms.RandomRotation(10),
        transforms.ColorJitter(brightness=0.2, contrast=0.2),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])


def get_fast_train_transforms() -> transforms.Compose:
    """64×64 transforms for fast CPU federated training."""
    return transforms.Compose([
        transforms.Resize((TRAIN_SIZE, TRAIN_SIZE)),
        transforms.RandomHorizontalFlip(),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])


def get_val_transforms() -> transforms.Compose:
    """224×224 transforms for validation and inference."""
    return transforms.Compose([
        transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])


def get_fast_val_transforms() -> transforms.Compose:
    """64×64 transforms for fast CPU validation."""
    return transforms.Compose([
        transforms.Resize((TRAIN_SIZE, TRAIN_SIZE)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])


class XRayDataLoader:
    def __init__(self, data_path: Optional[Path] = None):
        self.data_path = data_path or settings.XRAY_DATA_PATH

    def is_available(self) -> bool:
        p = Path(self.data_path)
        if not p.exists() or not (p / "train").exists():
            return False
        # Check at least one actual image file exists
        for cls in ["NORMAL", "PNEUMONIA"]:
            cls_dir = p / "train" / cls
            if cls_dir.exists():
                for ext in ("*.jpg", "*.jpeg", "*.png"):
                    if any(cls_dir.glob(ext)):
                        return True
        return False

    def get_info(self) -> dict:
        if not self.is_available():
            return {"available": False, "path": str(self.data_path)}
        info = {"available": True, "path": str(self.data_path), "splits": {}}
        total = 0
        for split in ["train", "val", "test"]:
            split_info = {}
            for cls in CLASSES:
                cls_dir = Path(self.data_path) / split / cls
                if cls_dir.exists():
                    count = sum(1 for f in cls_dir.rglob("*") if f.is_file())
                    split_info[cls] = count
                    total += count
            info["splits"][split] = split_info
        info["total_images"] = total
        return info

    def get_dataset(self, split: str = "train") -> XRayDataset:
        # Use fast (64×64) transforms for training, full (224×224) for val/test
        if split == "train":
            transform = get_fast_train_transforms()
        else:
            transform = get_fast_val_transforms()
        return XRayDataset(Path(self.data_path), split=split, transform=transform)

    def get_dataset_fullsize(self, split: str = "train") -> XRayDataset:
        """Full 224×224 dataset — for inference quality."""
        transform = get_train_transforms() if split == "train" else get_val_transforms()
        return XRayDataset(Path(self.data_path), split=split, transform=transform)

    def get_dataloader(
        self, split: str = "train", batch_size: int = 32, shuffle: bool = True
    ) -> DataLoader:
        ds = self.get_dataset(split)
        return DataLoader(ds, batch_size=batch_size, shuffle=shuffle, num_workers=0)


_xray_loader_instance: Optional[XRayDataLoader] = None


def get_xray_loader() -> XRayDataLoader:
    global _xray_loader_instance
    if _xray_loader_instance is None:
        _xray_loader_instance = XRayDataLoader()
    return _xray_loader_instance
