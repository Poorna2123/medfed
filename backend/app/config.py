"""
MedFed Configuration
Loads all settings from environment variables with sensible defaults.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from backend directory
load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env")

BASE_DIR = Path(__file__).parent.parent.parent  # project root


class Settings:
    # MongoDB
    MONGODB_URI: str = os.getenv("MONGODB_URI", "mongodb://localhost:27017/medfed")
    DB_NAME: str = "medfed"

    # JWT Security
    JWT_SECRET: str = os.getenv("JWT_SECRET", "medfed-dev-secret-change-in-production")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

    # Data paths
    DATA_DIR: Path = Path(os.getenv("DATA_DIR", str(BASE_DIR / "data")))
    MODEL_DIR: Path = Path(os.getenv("MODEL_DIR", str(BASE_DIR / "models")))
    DIABETES_DATA_PATH: Path = DATA_DIR / "diabetes" / "diabetic_data.csv"
    XRAY_DATA_PATH: Path = DATA_DIR / "chest_xray"

    # Federated Learning
    NUM_CLIENTS: int = int(os.getenv("NUM_CLIENTS", "3"))
    NUM_ROUNDS: int = int(os.getenv("NUM_ROUNDS", "10"))
    LOCAL_EPOCHS: int = int(os.getenv("LOCAL_EPOCHS", "2"))
    LEARNING_RATE: float = float(os.getenv("LEARNING_RATE", "0.001"))
    BATCH_SIZE: int = int(os.getenv("BATCH_SIZE", "32"))
    FL_STRATEGY: str = os.getenv("FL_STRATEGY", "fedavg")
    FL_SERVER_ADDRESS: str = os.getenv("FL_SERVER_ADDRESS", "0.0.0.0:8080")

    # Differential Privacy
    DP_ENABLED: bool = os.getenv("DP_ENABLED", "true").lower() == "true"
    DP_NOISE_MULTIPLIER: float = float(os.getenv("DP_NOISE_MULTIPLIER", "1.0"))
    DP_MAX_GRAD_NORM: float = float(os.getenv("DP_MAX_GRAD_NORM", "10.0"))
    DP_DELTA: float = float(os.getenv("DP_DELTA", "1e-5"))

    # CORS
    CORS_ORIGINS: list = os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://localhost:3000"
    ).split(",")

    # App
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"
    APP_ENV: str = os.getenv("APP_ENV", "development")

    # Hospital simulation names
    HOSPITAL_NAMES: list = ["Hospital Alpha", "Hospital Beta", "Hospital Gamma"]
    HOSPITAL_IDS: list = ["hospital_a", "hospital_b", "hospital_c"]


settings = Settings()
