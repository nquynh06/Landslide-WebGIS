import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_prediction_db
from app.core.config import settings
from app.main import app


@pytest.fixture
def client_without_database():
    app.dependency_overrides[get_prediction_db] = lambda: object()
    try:
        with TestClient(app) as http:
            yield http
    finally:
        app.dependency_overrides.pop(get_prediction_db, None)


def test_prediction_status_reports_postgis_and_missing_model(
    monkeypatch, tmp_path, client_without_database
):
    monkeypatch.setattr(settings, "research_root", str(tmp_path / "research"))
    monkeypatch.setattr(settings, "research_model_path", str(tmp_path / "missing-model.joblib"))
    monkeypatch.setattr(settings, "research_python", "")
    monkeypatch.setattr(
        "app.services.regional_prediction.postgis_rasters_ready",
        lambda db: True,
    )

    response = client_without_database.get("/api/v1/predictions/status")

    assert response.status_code == 200
    assert response.json()["status"] == "unavailable"
    assert response.json()["gis_configured"] is True
    assert response.json()["model_configured"] is False
    assert response.json()["analysis_radius_m"] == 3500
    assert response.json()["prediction_scope"] == "susceptibility_with_input_rainfall"


def test_prediction_returns_unavailable_instead_of_a_fallback_score(
    monkeypatch, tmp_path, client_without_database
):
    monkeypatch.setattr(settings, "research_root", str(tmp_path / "research"))
    monkeypatch.setattr(settings, "research_model_path", str(tmp_path / "missing-model.joblib"))
    monkeypatch.setattr(settings, "research_python", "")
    monkeypatch.setattr(
        "app.services.regional_prediction.postgis_rasters_ready",
        lambda db: True,
    )

    response = client_without_database.post(
        "/api/v1/predictions",
        json={
            "longitude": 103.5,
            "latitude": 21.5,
            "prediction_date": "2026-12-02",
            "province": "Son La",
            "rain_24h_mm": 25,
        },
    )

    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "MODEL_UNAVAILABLE"


def test_postgis_features_endpoint_returns_feature_vector(
    monkeypatch, client_without_database
):
    from app.core.feature_contract import REGION_FEATURES

    monkeypatch.setattr(
        "app.api.v1.endpoints.predictions.postgis_rasters_ready",
        lambda db: True,
    )
    monkeypatch.setattr(
        "app.api.v1.endpoints.predictions.extract_region_features",
        lambda db, longitude, latitude: {
            "prediction_status": "ok",
            "aoi_cell_count": 100,
            "valid_cell_count": 95,
            "gis_coverage": 0.95,
            "features": {name: 0.0 for name in REGION_FEATURES},
        },
    )

    response = client_without_database.post(
        "/api/v1/predictions/features",
        json={"longitude": 103.5, "latitude": 21.5},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["prediction_status"] == "ok"
    assert body["analysis_radius_m"] == 3500
    assert len(body["features"]) == 47
    assert body["gis_coverage"] == 0.95


def test_prediction_validates_coordinates(client_without_database):
    response = client_without_database.post(
        "/api/v1/predictions",
        json={
            "longitude": 103.5,
            "latitude": 91,
            "prediction_date": "2026-12-02",
        },
    )

    assert response.status_code == 422


def test_frontend_origin_is_allowed_for_api_preflight():
    response = TestClient(app).options(
        "/api/v1/predictions",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


@pytest.mark.parametrize('rain', [None, -1, 'NaN', 'Infinity', 'abc', True, False])
def test_prediction_requires_finite_nonnegative_rain(rain, client_without_database):
    payload = dict(longitude=103.5, latitude=21.5, prediction_date='2026-12-03')
    if rain is not None:
        payload['rain_24h_mm'] = rain
    assert client_without_database.post('/api/v1/predictions', json=payload).status_code == 422


def test_nonfinite_raw_json_returns_validation_error(client_without_database):
    response = client_without_database.post('/api/v1/predictions',
        content='{"longitude":103.5,"latitude":21.5,"prediction_date":"2026-12-03","rain_24h_mm":1e999}',
        headers={'Content-Type': 'application/json'})
    assert response.status_code == 422


@pytest.mark.parametrize('rain', [0, 25.5])
def test_prediction_scores_with_supplied_rain(monkeypatch, client_without_database, rain):
    monkeypatch.setattr('app.services.regional_prediction.prediction_readiness', lambda db: {
        'status': 'ready', 'message': 'Ready',
    })
    monkeypatch.setattr('app.services.regional_prediction.extract_region_features', lambda *args: {
        'prediction_status': 'ok', 'features': {'elevation_mean': 100}, 'gis_coverage': 0.95,
    })
    def score(rows):
        assert rows == [{'elevation_mean': 100, 'rain_24h_mm': rain}]
        return [{'score': 0.4, 'predicted_label': 1, 'threshold': 0.28839018936678334}]
    monkeypatch.setattr('app.services.regional_prediction.run_model', score)
    response = client_without_database.post('/api/v1/predictions', json={
        'longitude': 103.5, 'latitude': 21.5, 'prediction_date': '2026-12-03',
        'province': 'Son La', 'rain_24h_mm': rain,
    })
    assert response.status_code == 200
    body = response.json()
    assert body['score'] == 0.4
    assert body['rain_24h_mm'] == rain
    assert body['analysis_radius_m'] == 3500
    assert body['predicted_label'] == 1
    assert body['threshold'] == 0.28839018936678334


def test_unsupported_region_never_runs_model(monkeypatch, client_without_database):
    monkeypatch.setattr('app.services.regional_prediction.prediction_readiness', lambda db: {
        'status': 'ready', 'message': 'Ready',
    })
    monkeypatch.setattr('app.services.regional_prediction.extract_region_features', lambda *args: {
        'prediction_status': 'insufficient_coverage', 'features': None, 'gis_coverage': 0.5,
    })
    def unexpected(rows):
        pytest.fail('The model must not run on insufficient GIS coverage.')
    monkeypatch.setattr('app.services.regional_prediction.run_model', unexpected)
    response = client_without_database.post('/api/v1/predictions', json={
        'longitude': 103.5, 'latitude': 21.5, 'prediction_date': '2026-12-03', 'rain_24h_mm': 10,
    })
    assert response.status_code == 200
    assert response.json()['score'] is None
    assert response.json()['prediction_status'] == 'insufficient_coverage'


def test_forecast_prediction_fetches_rain_in_be_and_returns_provenance(monkeypatch, client_without_database):
    from datetime import date, datetime, timezone
    from app.schemas.rainfall_forecast import RainfallForecast
    forecast = RainfallForecast(
        longitude=103.5, latitude=21.5, prediction_date=date(2026, 12, 3), rain_24h_mm=2.3,
        window_start="2026-12-03T00:00:00+07:00", window_end="2026-12-04T00:00:00+07:00",
        fetched_at=datetime(2026, 12, 3, tzinfo=timezone.utc), grid_longitude=103.55, grid_latitude=21.45,
    )
    monkeypatch.setattr("app.api.v1.endpoints.predictions.get_rainfall_forecast", lambda *args: forecast)
    def predict(db, longitude, latitude, rain):
        assert rain == 2.3
        return {"prediction_status": "ok", "score": 0.4, "predicted_label": 1, "threshold": 0.28839018936678334}
    monkeypatch.setattr("app.api.v1.endpoints.predictions.predict_region", predict)
    payload = dict(longitude=103.5, latitude=21.5, prediction_date="2026-12-03", rainfall_source="open_meteo_forecast")
    response = client_without_database.post("/api/v1/predictions", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["rain_24h_mm"] == 2.3
    assert body["rainfall_source"] == "open_meteo_forecast"
    assert body["rainfall_forecast"]["weather_model"] == "ecmwf_ifs"
    assert body["rainfall_forecast"]["window_start"] == "2026-12-03T00:00:00+07:00"
    assert client_without_database.post("/api/v1/predictions", json={**payload, "rain_24h_mm": 999}).status_code == 422
