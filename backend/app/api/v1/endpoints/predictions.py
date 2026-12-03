from fastapi import APIRouter, HTTPException

from app.api.dependencies import PredictionDatabase
from app.schemas.predictions import (
    PredictionFeaturesOut,
    PredictionFeaturesRequest,
    PredictionOut,
    PredictionRequest,
    PredictionStatus,
)
from app.services.postgis_raster_features import (
    extract_region_features,
    postgis_rasters_ready,
)
from app.services.regional_prediction import predict_region, prediction_readiness

router = APIRouter(prefix="/predictions", tags=["Predictions"])


@router.get("/status", response_model=PredictionStatus)
def get_prediction_status(db: PredictionDatabase):
    """Report whether the model runtime and PostGIS raster inputs are ready."""
    return prediction_readiness(db)


@router.post(
    "/features",
    response_model=PredictionFeaturesOut,
    responses={503: {"description": "PostGIS raster data unavailable"}},
)
def get_prediction_features(payload: PredictionFeaturesRequest, db: PredictionDatabase):
    """Extract the fixed 3.5 km feature vector directly from PostGIS rasters."""
    if not postgis_rasters_ready(db):
        raise HTTPException(
            status_code=503,
            detail={
                "code": "RASTER_DATA_UNAVAILABLE",
                "message": "Required PostGIS raster tables are not ready.",
            },
        )
    result = extract_region_features(db, payload.longitude, payload.latitude)
    status = result["prediction_status"]
    return {
        **result,
        "longitude": payload.longitude,
        "latitude": payload.latitude,
        "analysis_radius_m": 3500,
        "message": (
            "Features were extracted from PostGIS rasters."
            if status == "ok"
            else "No feature vector was produced because the location or GIS coverage is unsupported."
        ),
    }


@router.post(
    "",
    response_model=PredictionOut,
    responses={503: {"description": "Model or PostGIS inference runtime unavailable"}},
)
def create_prediction(payload: PredictionRequest, db: PredictionDatabase):
    """Score final LR at 3.5 km with caller-supplied daily rainfall."""
    result = predict_region(db, payload.longitude, payload.latitude, payload.rain_24h_mm)
    status = result["prediction_status"]
    supported = status == "ok"
    return {
        "prediction_date": payload.prediction_date,
        "rain_24h_mm": payload.rain_24h_mm,
        "threshold": result.get("threshold"),
        "province": payload.province,
        "longitude": payload.longitude,
        "latitude": payload.latitude,
        "analysis_radius_m": 3500,
        "prediction_status": status,
        "score": result["score"] if supported else None,
        "predicted_label": result["predicted_label"] if supported else None,
        "gis_coverage": result.get("gis_coverage"),
        "prediction_scope": "susceptibility_with_input_rainfall",
        "message": (
            "Uses the supplied daily rainfall (mm); no rainfall API is fetched automatically."
            if supported
            else "No score was produced because the location or GIS coverage is unsupported."
        ),
    }
