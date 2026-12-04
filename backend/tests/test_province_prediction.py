from datetime import date, datetime, timezone

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.api.dependencies import get_prediction_db
from app.main import app
from app.schemas.rainfall_forecast import RainfallForecast


@pytest.fixture
def client():
    app.dependency_overrides[get_prediction_db] = lambda: object()
    with TestClient(app) as http:
        yield http
    app.dependency_overrides.pop(get_prediction_db, None)


def test_regions_route_rejects_invalid_limits_before_work(client):
    for limit in (0, 21, True, 2.5):
        response = client.post('/api/v1/predictions/regions', json={
            'prediction_date': '2026-12-04', 'limit': limit,
        })
        assert response.status_code == 422


def forecast(longitude, latitude, day):
    return RainfallForecast(longitude=longitude, latitude=latitude,
        prediction_date=day, rain_24h_mm=0.0, grid_longitude=longitude,
        grid_latitude=latitude, window_start='2026-12-04T00:00:00+07:00',
        window_end='2026-12-05T00:00:00+07:00', fetched_at=datetime.now(timezone.utc))


@pytest.fixture
def scan(monkeypatch):
    from app.services import province_prediction as service
    monkeypatch.setattr(service, 'prediction_readiness', lambda db: {'status': 'ready'})
    monkeypatch.setattr(service, 'validate_forecast_day', lambda day: None)
    candidates = [dict(longitude=103.0 + i * 0.08, latitude=21.5,
                       province='Son La' if i < 2 else 'Yen Bai', district='District')
                  for i in range(4)]
    monkeypatch.setattr(service, 'region_candidates', lambda db, province: candidates)
    monkeypatch.setattr(service, 'extract_region_features', lambda db, lon, lat, **kw: {
        'prediction_status': 'ok' if lon != candidates[3]['longitude'] else 'insufficient_coverage',
        'gis_coverage': 0.95, 'features': {'elevation_mean': 100.0},
    })
    monkeypatch.setattr(service, 'get_rainfall_forecasts',
        lambda locations, day: [forecast(p['longitude'], p['latitude'], day) for p in locations])
    def run(rows, *, operation='predict'):
        if operation == 'project':
            return [{'x': 350000, 'y': 2350000} for _ in rows]
        assert all(row['rain_24h_mm'] == 0.0 for row in rows)
        return [{'score': score, 'threshold': 0.3, 'predicted_label': 1}
                for score in (0.4, 0.9, 0.6)]
    monkeypatch.setattr(service, 'run_model', run)
    return service


def test_scan_ranks_all_supported_candidates_and_returns_features(scan):
    result = scan.predict_provinces(object(), date(2026, 12, 4), None, 2)
    assert [p['score'] for p in result['points']] == [0.9, 0.6]
    assert [p['rank'] for p in result['points']] == [1, 2]
    assert result['points'][0]['features']['elevation_mean'] == 100
    assert result['points'][0]['rain_24h_mm'] == 0
    assert result['candidate_count'] == 4
    assert result['evaluated_count'] == 3
    assert result['skipped_count'] == 1


def test_selection_suppresses_nearby_centers_across_provinces(scan):
    points = [dict(longitude=103, latitude=21, score=0.8, province='A'),
              dict(longitude=103.001, latitude=21, score=0.9, province='B'),
              dict(longitude=104, latitude=21, score=0.7, province='A')]
    selected = scan.select_regions(points, 20)
    assert [p['score'] for p in selected] == [0.9, 0.7]


def test_scan_never_scores_when_coverage_is_missing(scan, monkeypatch):
    monkeypatch.setattr(scan, 'extract_region_features', lambda *a, **kw: {
        'prediction_status': 'outside_aoi', 'features': None,
    })
    monkeypatch.setattr(scan, 'get_rainfall_forecasts', lambda *a: pytest.fail('No usable regions'))
    assert scan.predict_provinces(object(), date(2026, 12, 4), None, 20)['points'] == []


def test_missing_rain_fails_instead_of_ranking_partial_data(scan, monkeypatch):
    def missing(*args):
        raise HTTPException(503, detail={'code': 'RAINFALL_UNAVAILABLE'})
    monkeypatch.setattr(scan, 'get_rainfall_forecasts', missing)
    with pytest.raises(HTTPException) as error:
        scan.predict_provinces(object(), date(2026, 12, 4), None, 20)
    assert error.value.status_code == 503


def test_regions_endpoint_exposes_ranked_results(client, scan, monkeypatch):
    monkeypatch.setattr('app.api.v1.endpoints.predictions.predict_provinces', scan.predict_provinces)
    result = client.post('/api/v1/predictions/regions', json={
        'prediction_date': '2026-12-04', 'province': None, 'limit': 2,
    })
    assert result.status_code == 200, result.text
    assert len(result.json()['points']) == 2
    assert result.json()['points'][0]['analysis_radius_m'] == 3500


def test_unknown_province_is_rejected_before_grid_extraction():
    from app.services.province_prediction import region_candidates
    class Database:
        def scalars(self, query):
            class Result:
                def all(self):
                    return ['Dien Bien', 'Lai Chau', 'Son La', 'Yen Bai']
            return Result()
        def execute(self, *args):
            pytest.fail('Do not scan a province outside the study area')
    with pytest.raises(HTTPException) as error:
        region_candidates(Database(), 'Ha Noi')
    assert error.value.status_code == 422


def test_invalid_forecast_day_is_rejected_before_database_work():
    from datetime import timedelta
    from app.services.province_prediction import predict_provinces
    from app.services.rainfall_forecast import vietnam_today
    with pytest.raises(HTTPException) as error:
        predict_provinces(object(), vietnam_today() - timedelta(days=1), None, 20)
    assert error.value.status_code == 422


def test_scan_reports_real_processed_region_counts(scan, monkeypatch):
    events = []
    def rain(locations, day, *, on_progress):
        on_progress(len(locations), len(locations))
        return [forecast(p['longitude'], p['latitude'], day) for p in locations]
    monkeypatch.setattr(scan, 'get_rainfall_forecasts', rain)
    result = scan.predict_provinces(object(), date(2026, 12, 4), None, 2, on_progress=events.append)
    assert result['evaluated_count'] == 3
    gis = [event for event in events if event['stage'] == 'gis']
    assert gis[0]['completed'] == 0 and gis[-1]['completed'] == 4
    assert all(event['total'] == 4 for event in gis)
    assert [event['percent'] for event in events] == sorted(event['percent'] for event in events)
    assert {'preparing', 'verifying', 'gis', 'rainfall', 'model', 'ranking'} <= {e['stage'] for e in events}
    assert all(event['percent'] < 100 for event in events)


def test_stream_route_delivers_progress_then_validated_result(client, scan, monkeypatch):
    import json
    from app.services import prediction_stream as stream
    def database():
        yield object()
    monkeypatch.setattr(stream, 'get_prediction_db', database)
    def predict(db, day, province, limit, *, on_progress):
        on_progress(dict(stage='gis', percent=50, completed=2, total=4, message='Đã xử lý 2/4 vùng'))
        return scan.predict_provinces(db, day, province, limit)
    monkeypatch.setattr(stream, 'predict_provinces', predict)
    response = client.post('/api/v1/predictions/regions/stream', json={'prediction_date': '2026-12-04', 'limit': 2})
    assert response.status_code == 200
    events = [json.loads(line) for line in response.text.splitlines()]
    assert events[0]['type'] == 'progress' and events[0]['data']['completed'] == 2
    assert events[-1]['type'] == 'result'
    assert len(events[-1]['data']['points']) == 2


def test_stream_exposes_errors_without_a_success_result(client, monkeypatch):
    import json
    from app.services import prediction_stream as stream
    def database():
        yield object()
    monkeypatch.setattr(stream, 'get_prediction_db', database)
    def fail(*args, **kwargs):
        raise HTTPException(503, detail={'code': 'RAINFALL_UNAVAILABLE', 'message': 'Không lấy được mưa'})
    monkeypatch.setattr(stream, 'predict_provinces', fail)
    response = client.post('/api/v1/predictions/regions/stream', json={'prediction_date': '2026-12-04'})
    events = [json.loads(line) for line in response.text.splitlines()]
    assert events[-1]['type'] == 'error'
    assert events[-1]['error']['code'] == 'RAINFALL_UNAVAILABLE'
    assert not any(event['type'] == 'result' for event in events)


def test_closing_progress_stream_releases_the_worker_database_snapshot(monkeypatch):
    from threading import Event
    from app.services import prediction_stream as stream
    from app.schemas.predictions import RegionPredictionRequest
    closed, resume = Event(), Event()
    def database():
        try:
            yield object()
        finally:
            closed.set()
    def predict(*args, on_progress, **kwargs):
        on_progress(dict(stage='gis', percent=10, completed=1, total=20, message='GIS'))
        resume.wait(timeout=2)
        on_progress(dict(stage='gis', percent=20, completed=2, total=20, message='GIS'))
    monkeypatch.setattr(stream, 'get_prediction_db', database)
    monkeypatch.setattr(stream, 'predict_provinces', predict)
    events = stream.iter_prediction_events(RegionPredictionRequest(prediction_date='2026-12-04'))
    assert 'progress' in next(events)
    events.close()
    resume.set()
    assert closed.wait(timeout=2)
