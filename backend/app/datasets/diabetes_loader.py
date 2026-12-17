"""
Diabetes 130-US Hospitals Dataset Loader
Kaggle: https://www.kaggle.com/datasets/brandao/diabetes
"""
import logging
from pathlib import Path
from typing import Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler

from app.config import settings

logger = logging.getLogger(__name__)

# Target: readmitted <30 days = 1 (positive), else 0
TARGET_COL = "readmitted"
DROP_COLS = ["encounter_id", "patient_nbr"]

CATEGORICAL_COLS = [
    "race", "gender", "age", "admission_type_id", "discharge_disposition_id",
    "admission_source_id", "payer_code", "medical_specialty",
    "diag_1", "diag_2", "diag_3", "max_glu_serum", "A1Cresult",
    "metformin", "repaglinide", "nateglinide", "chlorpropamide", "glimepiride",
    "acetohexamide", "glipizide", "glyburide", "tolbutamide", "pioglitazone",
    "rosiglitazone", "acarbose", "miglitol", "troglitazone", "tolazamide",
    "examide", "citoglipton", "insulin", "glyburide-metformin", "glipizide-metformin",
    "glimepiride-pioglitazone", "metformin-rosiglitazone", "metformin-pioglitazone",
    "change", "diabetesMed",
]

NUMERICAL_COLS = [
    "time_in_hospital", "num_lab_procedures", "num_procedures",
    "num_medications", "number_outpatient", "number_emergency",
    "number_inpatient", "number_diagnoses",
]


class DiabetesDataLoader:
    def __init__(self, data_path: Optional[Path] = None):
        self.data_path = data_path or settings.DIABETES_DATA_PATH
        self.scaler = StandardScaler()
        self.encoders: dict = {}
        self.feature_names: list = []
        self.n_features: int = 0
        self._raw_df: Optional[pd.DataFrame] = None
        self._processed_df: Optional[pd.DataFrame] = None

    def is_available(self) -> bool:
        p = Path(self.data_path)
        return p.exists() and p.is_file()

    def get_info(self) -> dict:
        if not self.is_available():
            return {"available": False, "path": str(self.data_path)}
        try:
            df = pd.read_csv(self.data_path, nrows=5)
            total = sum(1 for _ in open(self.data_path)) - 1
            return {
                "available": True,
                "path": str(self.data_path),
                "num_records": total,
                "num_features": len(df.columns),
                "columns": list(df.columns),
            }
        except Exception as e:
            return {"available": False, "error": str(e), "path": str(self.data_path)}

    def load_and_preprocess(self) -> Tuple[np.ndarray, np.ndarray]:
        """Load, clean, encode, scale. Returns (X, y) as numpy arrays."""
        if not self.is_available():
            raise FileNotFoundError(
                f"Diabetes dataset not found at {self.data_path}. "
                "Please download from Kaggle and place at data/diabetes/diabetic_data.csv"
            )

        logger.info(f"Loading diabetes dataset from {self.data_path}")
        df = pd.read_csv(self.data_path)
        self._raw_df = df.copy()
        logger.info(f"Loaded {len(df)} rows, {len(df.columns)} columns")

        # Replace '?' with NaN
        df = df.replace("?", np.nan)

        # Drop identifiers
        df = df.drop(columns=[c for c in DROP_COLS if c in df.columns], errors="ignore")

        # Target encoding: <30 = 1 (readmitted within 30 days), else 0
        if TARGET_COL not in df.columns:
            raise ValueError(f"Target column '{TARGET_COL}' not found in dataset")
        df[TARGET_COL] = (df[TARGET_COL] == "<30").astype(int)

        # Drop rows where target is missing
        df = df.dropna(subset=[TARGET_COL])

        # Handle categoricals (from the known list)
        cat_cols_present = [c for c in CATEGORICAL_COLS if c in df.columns]
        for col in cat_cols_present:
            df[col] = df[col].fillna("Unknown")
            le = LabelEncoder()
            df[col] = le.fit_transform(df[col].astype(str))
            self.encoders[col] = le

        # Handle numericals
        num_cols_present = [c for c in NUMERICAL_COLS if c in df.columns]
        for col in num_cols_present:
            df[col] = pd.to_numeric(df[col], errors="coerce")
            df[col] = df[col].fillna(df[col].median())

        # Sweep ALL remaining feature columns — encode any that are still object type
        # This catches columns like 'weight' that have values like '[75-100)'
        feature_cols = [c for c in df.columns if c != TARGET_COL]
        for col in feature_cols:
            if df[col].dtype == object or str(df[col].dtype) == 'object':
                df[col] = df[col].fillna("Unknown")
                le = LabelEncoder()
                df[col] = le.fit_transform(df[col].astype(str))
                self.encoders[col] = le
            # Coerce any remaining non-numeric to NaN then fill median
            df[col] = pd.to_numeric(df[col], errors="coerce")
            if df[col].isna().any():
                df[col] = df[col].fillna(df[col].median() if not df[col].isna().all() else 0)

        X = df[feature_cols].values.astype(np.float32)
        y = df[TARGET_COL].values.astype(np.int64)

        # Scale features
        X = self.scaler.fit_transform(X)

        self.feature_names = feature_cols
        self.n_features = X.shape[1]
        self._processed_df = df
        logger.info(f"Preprocessed: X={X.shape}, y={y.shape}, pos_rate={y.mean():.3f}")
        return X, y

    def get_train_test_split(
        self, test_size: float = 0.2, random_state: int = 42
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        X, y = self.load_and_preprocess()
        return train_test_split(X, y, test_size=test_size, random_state=random_state, stratify=y)

    def encode_single_sample(self, sample: dict) -> np.ndarray:
        """Encode a single dict input for inference."""
        row = {}
        for col in self.feature_names:
            val = sample.get(col, 0)
            if col in self.encoders:
                try:
                    val = self.encoders[col].transform([str(val)])[0]
                except Exception:
                    val = 0
            row[col] = float(val)
        x = np.array([[row[col] for col in self.feature_names]], dtype=np.float32)
        x = self.scaler.transform(x)
        return x


_loader_instance: Optional[DiabetesDataLoader] = None


def get_diabetes_loader() -> DiabetesDataLoader:
    global _loader_instance
    if _loader_instance is None:
        _loader_instance = DiabetesDataLoader()
    return _loader_instance
