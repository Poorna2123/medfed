"""
MedFed Predictions API
"""
import io
import logging
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from PIL import Image
import torch
from torchvision import transforms

from app.auth.dependencies import require_any_role
from app.datasets.diabetes_loader import get_diabetes_loader
from app.federated.server import get_federated_server
from app.models.tabular_model import TabularTrainer, create_tabular_model
from app.models.image_model import (
    XRayTrainer, LightweightXRayCNN, XRayResNet,
    create_image_model, create_resnet_model, CLASSES
)
from app.schemas.prediction import (
    TabularPredictionRequest,
    TabularPredictionResponse,
    XRayPredictionResponse,
)
from app.security.audit_logger import log_event
from app.config import settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/predict", tags=["predictions"])

# ── Transforms ───────────────────────────────────────────────
# LightweightCNN uses 64×64 (trained size)
LIGHT_SIZE = 64
light_transform = transforms.Compose([
    transforms.Resize((LIGHT_SIZE, LIGHT_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])

# ResNet18 uses 224×224
RESNET_SIZE = 224
resnet_transform = transforms.Compose([
    transforms.Resize((RESNET_SIZE, RESNET_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])

# Threshold for detecting model type by file size
# LightweightCNN ≈ 765 KB,  ResNet18 ≈ 44 MB
LIGHTWEIGHT_MAX_BYTES = 5 * 1024 * 1024  # 5 MB


def _load_image_model_from_file(model_file: Path):
    """
    Try to load the correct model architecture based on file size,
    then verify with a test forward pass.
    Returns (model, transform) or (None, None) on failure.
    """
    size_bytes = model_file.stat().st_size
    is_lightweight = size_bytes < LIGHTWEIGHT_MAX_BYTES

    candidates = []
    if is_lightweight:
        # Try LightweightCNN first (new models)
        candidates = [
            (create_image_model, light_transform, "LightweightXRayCNN"),
            (create_resnet_model, resnet_transform, "XRayResNet18"),
        ]
    else:
        # Try ResNet first (old 44MB models)
        candidates = [
            (create_resnet_model, resnet_transform, "XRayResNet18"),
            (create_image_model, light_transform, "LightweightXRayCNN"),
        ]

    for factory, tf, arch_name in candidates:
        try:
            model = factory()
            state = torch.load(model_file, map_location="cpu", weights_only=True)
            model.load_state_dict(state)
            model.eval()

            # Verify with a test forward pass
            img_size = LIGHT_SIZE if arch_name == "LightweightXRayCNN" else RESNET_SIZE
            dummy = torch.zeros(1, 3, img_size, img_size)
            with torch.no_grad():
                out = model(dummy)
            assert out.shape == (1, 2), f"Unexpected output shape {out.shape}"

            logger.info(f"Loaded {arch_name} from {model_file.name} ({size_bytes//1024}KB)")
            return model, tf

        except Exception as e:
            logger.debug(f"  {arch_name} failed: {e}")
            continue

    logger.error(f"Could not load any architecture from {model_file.name}")
    return None, None


# Module-level cache: (model, transform) for the current session
_image_model_cache = None
_image_transform_cache = None


def _get_or_load_image_model():
    """
    Return (model, transform).
    Tries in-memory server model first, then scans disk for newest compatible file.
    """
    global _image_model_cache, _image_transform_cache

    # 1. In-memory model set by the training server
    server = get_federated_server()
    mem_model = server.get_global_image_model()
    if mem_model is not None:
        # Determine correct transform from model type
        if isinstance(mem_model, LightweightXRayCNN):
            return mem_model, light_transform
        else:
            return mem_model, resnet_transform

    # 2. Cached from previous disk load
    if _image_model_cache is not None:
        return _image_model_cache, _image_transform_cache

    # 3. Load from disk — prefer newest file that works
    model_files = sorted(
        settings.MODEL_DIR.glob("image_*.pt"),
        key=lambda f: f.stat().st_mtime,
        reverse=True,
    )
    if not model_files:
        return None, None

    # Try newest LightweightCNN models first (small files), then fall back to old
    small_files = [f for f in model_files if f.stat().st_size < LIGHTWEIGHT_MAX_BYTES]
    large_files = [f for f in model_files if f.stat().st_size >= LIGHTWEIGHT_MAX_BYTES]

    for f in (small_files + large_files):
        model, tf = _load_image_model_from_file(f)
        if model is not None:
            _image_model_cache = model
            _image_transform_cache = tf
            server._global_image_model = model
            return model, tf

    return None, None


def _get_or_load_tabular_model():
    """Get the in-memory global tabular model, or load latest saved model from disk."""
    server = get_federated_server()
    model = server.get_global_tabular_model()
    if model is not None:
        return model

    model_files = sorted(
        settings.MODEL_DIR.glob("tabular_*.pt"),
        key=lambda f: f.stat().st_mtime, reverse=True
    )
    if not model_files:
        return None

    loader = get_diabetes_loader()
    if loader._processed_df is None:
        try:
            loader.load_and_preprocess()
        except Exception as e:
            logger.error(f"Cannot preprocess dataset: {e}")
            return None

    n_features = loader.n_features
    if n_features == 0:
        return None

    model = create_tabular_model(n_features)
    try:
        state = torch.load(model_files[0], map_location="cpu", weights_only=True)
        model.load_state_dict(state)
        model.eval()
        server._global_tabular_model = model
        logger.info(f"Loaded tabular model from disk: {model_files[0].name}")
        return model
    except Exception as e:
        logger.error(f"Failed to load tabular model: {e}")
        return None


# ── Routes ───────────────────────────────────────────────────

@router.post("/tabular", response_model=TabularPredictionResponse)
async def predict_tabular(
    req: TabularPredictionRequest,
    current_user: dict = Depends(require_any_role),
):
    loader = get_diabetes_loader()
    if not loader.is_available():
        raise HTTPException(
            status_code=503,
            detail="Diabetes dataset not found. Place diabetic_data.csv in data/diabetes/.",
        )

    try:
        if loader._processed_df is None:
            loader.load_and_preprocess()
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Dataset preprocessing failed: {str(e)}")

    model = _get_or_load_tabular_model()
    if model is None:
        raise HTTPException(
            status_code=503,
            detail="No trained tabular model found. Run a Diabetes federated training session first.",
        )

    try:
        x = loader.encode_single_sample(req.model_dump())
        trainer = TabularTrainer(model)
        result = trainer.predict_single(x)

        await log_event("prediction_requested", user_id=current_user.get("user_id"), details={"type": "tabular"})

        return TabularPredictionResponse(
            prediction=result["prediction"],
            predicted_class=result["predicted_class"],
            probability_readmitted=result["probability_readmitted"],
            probability_not_readmitted=result["probability_not_readmitted"],
            confidence=result["confidence"],
            model_version="global_tabular_v1",
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Tabular prediction failed")
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")


@router.post("/xray", response_model=XRayPredictionResponse)
async def predict_xray(
    file: UploadFile = File(...),
    current_user: dict = Depends(require_any_role),
):
    if file.content_type not in ("image/jpeg", "image/jpg", "image/png"):
        raise HTTPException(
            status_code=400,
            detail="Invalid file type. Upload a JPEG or PNG chest X-ray image.",
        )

    model, img_transform = _get_or_load_image_model()
    if model is None:
        raise HTTPException(
            status_code=503,
            detail="No trained image model found. Run a Chest X-Ray federated training session first.",
        )

    try:
        contents = await file.read()
        img = Image.open(io.BytesIO(contents)).convert("RGB")
        img_tensor = img_transform(img)  # uses correct size for loaded model

        trainer = XRayTrainer(model)
        result = trainer.predict_image(img_tensor)

        await log_event(
            "prediction_requested",
            user_id=current_user.get("user_id"),
            details={"type": "xray", "filename": file.filename},
        )

        return XRayPredictionResponse(
            prediction=result["prediction"],
            predicted_class=result["predicted_class"],
            probability_normal=result["probability_normal"],
            probability_pneumonia=result["probability_pneumonia"],
            confidence=result["confidence"],
            model_version="global_xray_v1",
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("X-ray prediction failed")
        raise HTTPException(status_code=500, detail=f"X-ray prediction error: {str(e)}")


@router.get("/datasets")
async def get_dataset_info(current_user: dict = Depends(require_any_role)):
    from app.datasets.diabetes_loader import DiabetesDataLoader
    from app.datasets.xray_loader import XRayDataLoader

    model_img, _ = _get_or_load_image_model()
    model_tab = _get_or_load_tabular_model()

    return {
        "datasets": [
            {
                "id": "diabetes",
                "name": "Diabetes 130-US Hospitals",
                "type": "tabular",
                "task": "Readmission Prediction",
                "experiment": "Experiment 1: Federated Tabular Healthcare Prediction",
                "info": DiabetesDataLoader().get_info(),
                "model_available": model_tab is not None,
            },
            {
                "id": "chest_xray",
                "name": "Chest X-Ray Pneumonia",
                "type": "image",
                "task": "Normal vs Pneumonia Classification",
                "experiment": "Experiment 2: Federated Chest X-Ray Classification",
                "info": XRayDataLoader().get_info(),
                "model_available": model_img is not None,
            },
        ],
        "multimodal_note": (
            "Tabular and Image datasets are evaluated as separate federated experiments "
            "because they do not contain verified patient-level linkage."
        ),
    }


@router.get("/model-status")
async def model_status(current_user: dict = Depends(require_any_role)):
    """Check which trained models are available."""
    tabular_model = _get_or_load_tabular_model()
    image_model, img_tf = _get_or_load_image_model()
    tabular_files = list(settings.MODEL_DIR.glob("tabular_*.pt"))
    image_files = list(settings.MODEL_DIR.glob("image_*.pt"))

    img_arch = "unknown"
    if image_model is not None:
        if isinstance(image_model, LightweightXRayCNN):
            img_arch = "LightweightXRayCNN (64×64)"
        else:
            img_arch = "XRayResNet18 (224×224)"

    return {
        "tabular_model_ready": tabular_model is not None,
        "image_model_ready": image_model is not None,
        "image_model_architecture": img_arch,
        "tabular_model_files": len(tabular_files),
        "image_model_files": len(image_files),
        "message": (
            "Ready for predictions" if (tabular_model or image_model)
            else "No trained models found. Run federated training first."
        ),
    }
