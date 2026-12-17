from pydantic import BaseModel
from typing import Optional


class TabularPredictionRequest(BaseModel):
    age: Optional[str] = "[50-60)"
    gender: Optional[str] = "Female"
    race: Optional[str] = "Caucasian"
    time_in_hospital: Optional[int] = 5
    num_lab_procedures: Optional[int] = 40
    num_procedures: Optional[int] = 1
    num_medications: Optional[int] = 15
    number_outpatient: Optional[int] = 0
    number_emergency: Optional[int] = 0
    number_inpatient: Optional[int] = 0
    number_diagnoses: Optional[int] = 7
    admission_type_id: Optional[int] = 1
    discharge_disposition_id: Optional[int] = 1
    admission_source_id: Optional[int] = 7
    A1Cresult: Optional[str] = "None"
    max_glu_serum: Optional[str] = "None"
    insulin: Optional[str] = "No"
    diabetesMed: Optional[str] = "Yes"
    change: Optional[str] = "No"


class TabularPredictionResponse(BaseModel):
    prediction: str
    predicted_class: int
    probability_readmitted: float
    probability_not_readmitted: float
    confidence: float
    model_version: Optional[str] = None
    disclaimer: str = (
        "MedFed provides AI-generated predictions for educational and research "
        "purposes only. These predictions are not medical diagnoses and should "
        "not be used for clinical decision-making."
    )


class XRayPredictionResponse(BaseModel):
    prediction: str
    predicted_class: int
    probability_normal: float
    probability_pneumonia: float
    confidence: float
    model_version: Optional[str] = None
    disclaimer: str = (
        "AI prediction for educational and research purposes only. Not a medical diagnosis."
    )
