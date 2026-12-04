from datetime import date

from fastapi import HTTPException
from fastapi.testclient import TestClient
import httpx
import pytest

from app.core.config import settings
from app.main import app
from app.services import rainfall_forecast as service


@pytest.fixture(autouse=True)
def forecast_environment(monkeypatch):
    service._fetch.cache_clear()
    service._fetch_batch.cache_clear()
    monkeypatch.setattr(service, "vietnam_today", lambda: date(2026, 12, 3))
    monkeypatch.setattr(settings, "rainfall_provider", "open_meteo")
    yield
    service._fetch.cache_clear()
    service._fetch_batch.cache_clear()


def upstream(rain=None):
    return {
        "latitude": 21.45, "longitude": 103.55, "utc_offset_seconds": 25200,
        "daily_units": {"precipitation_sum": "mm"},
        "daily": {"time": ["2026-12-03", "2026-12-04", "2026-12-05"],
                  "precipitation_sum": rain if rain is not None else [0.0, 2.3, 5.0]},
    }


def response(data):
    return httpx.Response(200, json=data, request=httpx.Request("GET", service.FORECAST_URL))


def test_daily_forecast_uses_mm_local_calendar_and_caches_zero_rain(monkeypatch):
    calls = []
    def get(url, *, params, timeout):
        calls.append(params)
        assert url == service.FORECAST_URL and timeout == 10
        assert params["timezone"] == "Asia/Ho_Chi_Minh"
        assert params["daily"] == "precipitation_sum"
        assert params["models"] == "ecmwf_ifs"
        return response(upstream())
    monkeypatch.setattr(service.httpx, "get", get)
    today = service.get_rainfall_forecast(103.5, 21.5, date(2026, 12, 3))
    tomorrow = service.get_rainfall_forecast(103.5, 21.5, date(2026, 12, 4))
    assert today.rain_24h_mm == 0 and tomorrow.rain_24h_mm == 2.3
    assert today.window_start.isoformat() == "2026-12-03T00:00:00+07:00"
    assert today.window_end.isoformat() == "2026-12-04T00:00:00+07:00"
    assert today.grid_longitude == 103.55
    assert today.fetched_at == tomorrow.fetched_at
    assert len(calls) == 1


@pytest.mark.parametrize("invalid", [None, -1, True, "2.3", float("inf"), float("nan")])
def test_invalid_rain_is_unavailable_and_not_cached_as_zero(monkeypatch, invalid):
    calls = []
    def get(*args, **kwargs):
        calls.append(1)
        data = upstream([invalid, 2.3, 5.0] if len(calls) == 1 else [0.0, 2.3, 5.0])
        # httpx's JSON encoder rejects nonfinite JSON; supply the parsed result directly.
        result = response(upstream())
        result.json = lambda: data
        return result
    monkeypatch.setattr(service.httpx, "get", get)
    with pytest.raises(HTTPException) as error:
        service.get_rainfall_forecast(103.5, 21.5, date(2026, 12, 3))
    assert error.value.status_code == 503
    assert service.get_rainfall_forecast(103.5, 21.5, date(2026, 12, 3)).rain_24h_mm == 0
    assert len(calls) == 2


@pytest.mark.parametrize("change", ["timezone", "units", "dates"])
def test_rejects_incorrect_time_or_units(monkeypatch, change):
    data = upstream()
    if change == "timezone": data["utc_offset_seconds"] = 0
    if change == "units": data["daily_units"]["precipitation_sum"] = "inch"
    if change == "dates": data["daily"]["time"][0] = "2026-12-02"
    monkeypatch.setattr(service.httpx, "get", lambda *args, **kwargs: response(data))
    with pytest.raises(HTTPException) as error:
        service.get_rainfall_forecast(103.5, 21.5, date(2026, 12, 3))
    assert error.value.status_code == 503


def test_timeout_is_exposed_as_readable_service_error(monkeypatch):
    def fail(*args, **kwargs):
        raise httpx.ReadTimeout("timeout")
    monkeypatch.setattr(service.httpx, "get", fail)
    with TestClient(app) as client:
        result = client.get("/api/v1/rainfall/forecast", params={
            "longitude": 103.5, "latitude": 21.5, "prediction_date": "2026-12-03",
        })
    assert result.status_code == 503
    assert result.json()["detail"]["code"] == "RAINFALL_UNAVAILABLE"


def test_date_limits_validate_before_external_call(monkeypatch):
    monkeypatch.setattr(service.httpx, "get", lambda *args, **kwargs: pytest.fail("Unexpected external call"))
    with TestClient(app) as client:
        for day in ("2026-12-02", "2026-12-06"):
            result = client.get("/api/v1/rainfall/forecast", params={
                "longitude": 103.5, "latitude": 21.5, "prediction_date": day,
            })
            assert result.status_code == 422
        result = client.get("/api/v1/rainfall/forecast", params={
            "longitude": 103.5, "latitude": 91, "prediction_date": "2026-12-03",
        })
        assert result.status_code == 422


def test_cache_refreshes_after_time_bucket_changes(monkeypatch):
    calls = []
    ticks = iter([0, 1, 1801])
    monkeypatch.setattr(service, "monotonic", lambda: next(ticks))
    def get(*args, **kwargs):
        calls.append(1)
        return response(upstream())
    monkeypatch.setattr(service.httpx, "get", get)
    for _ in range(3):
        service.get_rainfall_forecast(103.5, 21.5, date(2026, 12, 3))
    assert len(calls) == 2


def test_batch_forecast_preserves_location_order_and_zero_rain(monkeypatch):
    calls = []
    def get(url, *, params, timeout):
        calls.append(params)
        assert params['longitude'] == '103.5,104.0'
        return response([upstream(), upstream([7.0, 2.3, 5.0])])
    monkeypatch.setattr(service.httpx, 'get', get)
    points = [dict(longitude=103.5, latitude=21.5), dict(longitude=104.0, latitude=22.0)]
    result = service.get_rainfall_forecasts(points, date(2026, 12, 3))
    assert [r.rain_24h_mm for r in result] == [0.0, 7.0]
    assert [r.longitude for r in result] == [103.5, 104.0]
    assert len(calls) == 1


def test_batch_forecast_rejects_incomplete_response(monkeypatch):
    monkeypatch.setattr(service.httpx, 'get', lambda *a, **kw: response([upstream()]))
    with pytest.raises(HTTPException) as error:
        service.get_rainfall_forecasts([
            dict(longitude=103.5, latitude=21.5), dict(longitude=104.0, latitude=22.0),
        ], date(2026, 12, 3))
    assert error.value.status_code == 503


def test_batch_retries_transient_connection_failure_with_actual_rain(monkeypatch):
    calls = []
    def get(*args, **kwargs):
        calls.append(1)
        if len(calls) == 1:
            raise httpx.ConnectTimeout('transient connection timeout')
        return response([upstream([4.5, 2.3, 5.0]), upstream([8.0, 2.3, 5.0])])
    monkeypatch.setattr(service.httpx, 'get', get)
    result = service.get_rainfall_forecasts([
        dict(longitude=103.5, latitude=21.5), dict(longitude=104.0, latitude=22.0),
    ], date(2026, 12, 3))
    assert [point.rain_24h_mm for point in result] == [4.5, 8.0]
    assert len(calls) == 2


def test_cancelled_rainfall_scan_does_not_start_all_queued_batches(monkeypatch):
    from threading import Event, Timer
    gate = Event()
    calls = []
    points = [dict(longitude=103 + i * 0.0001, latitude=21.5) for i in range(250)]
    def get(*args, **kwargs):
        longitude = float(kwargs['params']['longitude'].split(',')[0])
        calls.append(longitude)
        if longitude != 103:
            gate.wait(timeout=2)
        return response([upstream() for _ in range(50)])
    class Cancelled(Exception):
        pass
    def cancel(completed, total):
        raise Cancelled()
    monkeypatch.setattr(service.httpx, 'get', get)
    timer = Timer(0.25, gate.set)
    timer.start()
    try:
        with pytest.raises(Cancelled):
            service.get_rainfall_forecasts(points, date(2026, 12, 3), on_progress=cancel)
    finally:
        gate.set()
        timer.cancel()
    assert max(calls) < points[200]['longitude']
