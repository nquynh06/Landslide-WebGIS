from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.feature_contract import ANALYSIS_RADIUS_M, PREDICTION_SCOPE
from app.services.model_provenance import model_artifacts, postgis_sources_match
from app.services.postgis_raster_features import extract_region_features, postgis_rasters_ready

from app.services.model_runtime import run_model


def prediction_readiness(db: Session) -> dict:
    model_configured = gis_configured = runtime_configured = False
    missing = []
    try:
        fingerprint = model_artifacts()
        model_configured = True
    except (OSError, ValueError, KeyError, TypeError):
        missing.append('verified final LR release in backend/models')
    if model_configured:
        try:
            run_model([])
            runtime_configured = True
        except HTTPException:
            missing.append('compatible LR Python runtime')
    try:
        gis_configured = postgis_rasters_ready(db)
        if gis_configured and model_configured:
            gis_configured = postgis_sources_match(db, fingerprint)
        if not gis_configured:
            missing.append('PostGIS rasters and AOI matching the final training sources')
    except SQLAlchemyError:
        gis_configured = False
        db.rollback()
        missing.append('accessible PostGIS raster data')
    ready = model_configured and gis_configured and runtime_configured
    return dict(
        status='ready' if ready else 'unavailable', model_configured=model_configured,
        gis_configured=gis_configured, runtime_configured=runtime_configured,
        analysis_radius_m=ANALYSIS_RADIUS_M, prediction_scope=PREDICTION_SCOPE,
        message='Model LR final sẵn sàng; chọn mưa dự báo hoặc nhập lượng mưa thủ công.' if ready else 'Prediction unavailable: ' + ', '.join(missing) + '.',
    )


def predict_region(db: Session, longitude: float, latitude: float, rain_24h_mm: float) -> dict:
    readiness = prediction_readiness(db)
    if readiness['status'] != 'ready':
        raise HTTPException(status_code=503, detail={'code': 'MODEL_UNAVAILABLE', 'message': readiness['message']})
    result = extract_region_features(db, longitude, latitude)
    if result['prediction_status'] != 'ok':
        return {**result, 'score': None, 'predicted_label': None, 'threshold': None}
    prediction = run_model([{**result['features'], 'rain_24h_mm': rain_24h_mm}])[0]
    return {**result, **prediction}
