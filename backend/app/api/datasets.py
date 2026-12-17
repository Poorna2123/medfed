"""
MedFed Datasets API
"""
from fastapi import APIRouter, Depends

from app.auth.dependencies import require_any_role
from app.datasets.diabetes_loader import DiabetesDataLoader
from app.datasets.xray_loader import XRayDataLoader

router = APIRouter(prefix="/api/datasets", tags=["datasets"])


@router.get("")
async def list_datasets(current_user: dict = Depends(require_any_role)):
    diabetes = DiabetesDataLoader()
    xray = XRayDataLoader()
    return {
        "datasets": [
            {
                "id": "diabetes",
                "name": "Diabetes 130-US Hospitals",
                "type": "Structured / Tabular",
                "task": "Readmission Prediction",
                "experiment": "Experiment 1: Federated Tabular Healthcare Prediction",
                "kaggle": "https://www.kaggle.com/datasets/brandao/diabetes",
                "info": diabetes.get_info(),
            },
            {
                "id": "chest_xray",
                "name": "Chest X-Ray Pneumonia",
                "type": "Medical Image",
                "task": "Normal vs Pneumonia Classification",
                "experiment": "Experiment 2: Federated Chest X-Ray Classification",
                "kaggle": "https://www.kaggle.com/datasets/paultimothymooney/chest-xray-pneumonia",
                "info": xray.get_info(),
            },
        ],
        "disclaimer": (
            "Tabular and Image datasets are evaluated as separate federated experiments "
            "because they do not contain verified patient-level linkage."
        ),
    }


@router.get("/{dataset_id}")
async def get_dataset(dataset_id: str, current_user: dict = Depends(require_any_role)):
    if dataset_id == "diabetes":
        info = DiabetesDataLoader().get_info()
        return {
            "id": "diabetes",
            "name": "Diabetes 130-US Hospitals",
            "type": "Structured / Tabular",
            "task": "Readmission Prediction",
            "info": info,
        }
    elif dataset_id == "chest_xray":
        info = XRayDataLoader().get_info()
        return {
            "id": "chest_xray",
            "name": "Chest X-Ray Pneumonia",
            "type": "Medical Image",
            "task": "Normal vs Pneumonia Classification",
            "info": info,
        }
    from fastapi import HTTPException
    raise HTTPException(status_code=404, detail="Dataset not found")
