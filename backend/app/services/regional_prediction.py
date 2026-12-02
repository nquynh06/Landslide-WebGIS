from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.services.postgis_raster_features import postgis_rasters_ready


def prediction_readiness(db: Session) -> dict:
    model_configured = settings.model_bundle_path.is_file()
    gis_configured = postgis_rasters_ready(db)
    runtime_configured = False
    missing = []
    if not model_configured:
        missing.append("trained fixed5km_v1 model bundle")
    if not gis_configured:
        missing.append("PostGIS raster tables in raster_data")
    missing.append("PostGIS inference adapter with source-fingerprint validation")
    return {
        "status": "unavailable",
        "model_configured": model_configured,
        "gis_configured": gis_configured,
        "runtime_configured": runtime_configured,
        "analysis_radius_m": 5000,
        "prediction_scope": "static_susceptibility_without_rainfall",
        "message": "Prediction is unavailable; configure: " + ", ".join(missing) + ".",
    }


def predict_region(db: Session, longitude: float, latitude: float) -> dict:
    readiness = prediction_readiness(db)
    raise HTTPException(
        status_code=503,
        detail={
            "code": "MODEL_UNAVAILABLE",
            "message": readiness["message"],
        },
    )
