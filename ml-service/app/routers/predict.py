"""
KrishiSahayak - Crop Prediction Router
Handles POST /api/predict endpoint with SHAP explainability.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

# ── Lazy-loaded predictor ──────────────────────────────────────────
_predictor = None

def get_predictor():
    global _predictor
    if _predictor is None:
        from app.models.crop_model import CropPredictor
        _predictor = CropPredictor()
    return _predictor


# ── Request / Response schemas ──────────────────────────────────

class PredictionRequest(BaseModel):
    model_config = {
        "populate_by_name": True,
        "json_schema_extra": {
            "examples": [{
                "N": 90, "P": 42, "K": 43, "pH": 6.5,
                "temperature": 28.0, "humidity": 65.0, "rainfall": 720.0,
                "district": "Pune", "top_k": 3
            }]
        }
    }

    N: float = Field(..., ge=0, le=300, description="Nitrogen content (kg/ha)")
    P: float = Field(..., ge=0, le=200, description="Phosphorus content (kg/ha)")
    K: float = Field(..., ge=0, le=300, description="Potassium content (kg/ha)")
    pH: float = Field(..., ge=3.0, le=10.0, alias="pH", description="Soil pH (3.0-10.0)")
    temperature: float = Field(..., ge=5.0, le=50.0, description="Temperature (C)")
    humidity: float = Field(..., ge=10.0, le=100.0, description="Relative humidity (%)")
    rainfall: float = Field(..., ge=50.0, le=5000.0, description="Annual rainfall (mm)")
    district: str = Field(..., description="Maharashtra district name")
    top_k: Optional[int] = Field(default=3, ge=1, le=5, description="Number of top crops")

    @field_validator("district")
    @classmethod
    def validate_district(cls, v):
        return v.strip().title()


class FeatureExplanation(BaseModel):
    feature: str
    impact: float
    direction: str


class SeedVariety(BaseModel):
    name: str
    yield_info: Optional[str] = None
    notes: Optional[str] = None


class RecommendedVariety(BaseModel):
    variety: str
    variety_type: str
    suitability_score: float
    yield_potential: str
    notes: str
    reason_text: str
    suitable_districts: Optional[str] = None


class CropResult(BaseModel):
    crop: str
    confidence: float
    emoji: str
    season: str
    duration_days: int
    water_need: str
    market_price_range: str
    growth_stages: list
    tips: str
    image_url: str
    explanations: Optional[List[FeatureExplanation]] = None
    seed_varieties: Optional[dict] = None
    recommended_varieties: Optional[List[RecommendedVariety]] = None


class PredictionResponse(BaseModel):
    success: bool
    district: str
    predictions: list
    input_summary: dict
    shap_enabled: bool = False


# ── Endpoints ───────────────────────────────────────────────────

@router.post("/predict", response_model=PredictionResponse)
async def predict_crops(request: PredictionRequest):
    """Predict the best crops with SHAP-based explanations."""
    try:
        predictor = get_predictor()
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))

    try:
        logger.info(f"Prediction request for district: {request.district}")

        predictions = predictor.predict(
            N=request.N, P=request.P, K=request.K,
            pH=request.pH, temperature=request.temperature,
            humidity=request.humidity, rainfall=request.rainfall,
            district=request.district, top_k=request.top_k,
        )

        return PredictionResponse(
            success=True,
            district=request.district,
            predictions=predictions,
            input_summary={
                "N": request.N, "P": request.P, "K": request.K,
                "pH": request.pH, "temperature": request.temperature,
                "humidity": request.humidity, "rainfall": request.rainfall,
            },
            shap_enabled=predictor.has_shap,
        )

    except Exception as e:
        logger.error(f"Prediction error: {e}")
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")


@router.get("/districts")
async def get_districts():
    """Return list of all supported Maharashtra districts."""
    try:
        predictor = get_predictor()
        return {
            "success": True,
            "districts": predictor.supported_districts,
            "count": len(predictor.supported_districts)
        }
    except FileNotFoundError:
        # Fallback district list when model not trained
        fallback = [
            "Ahmednagar","Akola","Amravati","Aurangabad","Beed","Bhandara","Buldhana",
            "Chandrapur","Dhule","Gadchiroli","Gondia","Hingoli","Jalgaon","Jalna",
            "Kolhapur","Latur","Mumbai","Nagpur","Nanded","Nandurbar","Nashik",
            "Osmanabad","Palghar","Parbhani","Pune","Raigad","Ratnagiri","Sangli",
            "Satara","Sindhudurg","Solapur","Thane","Wardha","Washim","Yavatmal"
        ]
        return {"success": True, "districts": fallback, "count": len(fallback)}


@router.get("/crops")
async def get_crops():
    """Return list of all supported crops with details."""
    from app.models.crop_model import CROP_INFO
    return {
        "success": True,
        "crops": list(CROP_INFO.keys()),
        "details": CROP_INFO,
        "count": len(CROP_INFO)
    }


@router.get("/health")
async def health_check():
    """Check if prediction service is running."""
    try:
        predictor = get_predictor()
        return {
            "status": "healthy",
            "model_loaded": True,
            "model_name": predictor.metadata.get("model_name", "Unknown"),
            "shap_enabled": predictor.has_shap,
            "supported_crops": len(predictor.supported_crops),
            "supported_districts": len(predictor.supported_districts),
        }
    except FileNotFoundError:
        return {
            "status": "degraded",
            "model_loaded": False,
            "message": "Model not trained. Run training pipeline first.",
        }
