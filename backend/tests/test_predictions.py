import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_db
from app.core.config import settings
from app.main import app


@pytest.fixture
def client_without_database():
    app.dependency_overrides[get_db] = lambda: object()
    try:
        with TestClient(app) as http:
            yield http
    finally:
        app.dependency_overrides.pop(get_db, None)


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
    assert response.json()["analysis_radius_m"] == 5000
    assert response.json()["prediction_scope"] == "static_susceptibility_without_rainfall"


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
    assert body["analysis_radius_m"] == 5000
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
