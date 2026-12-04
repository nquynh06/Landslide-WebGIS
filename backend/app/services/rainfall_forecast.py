"""Forecast daily precipitation; keep it separate from rainfall observations."""
from datetime import date, datetime, time, timedelta, timezone
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor
from collections.abc import Callable
from collections import deque
import math
from time import monotonic

from fastapi import HTTPException
import httpx

from app.core.config import settings
from app.schemas.rainfall_forecast import RainfallForecast

VIETNAM = timezone(timedelta(hours=7))
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


def vietnam_today() -> date:
    return datetime.now(VIETNAM).date()


def unavailable() -> HTTPException:
    return HTTPException(status_code=503, detail={
        "code": "RAINFALL_UNAVAILABLE",
        "message": "Không lấy được mưa dự báo Open-Meteo. Thử lại hoặc chọn nhập mưa thủ công; dữ liệu thiếu không được thay bằng 0.",
    })


def _request_forecast(params: dict) -> httpx.Response:
    for attempt in range(3):
        try:
            response = httpx.get(FORECAST_URL, params=params, timeout=10)
            response.raise_for_status()
            return response
        except httpx.TransportError:
            # A connect/read timeout does not make a usable rainfall value. Retry
            # only the failed request, at most twice, before reporting unavailable.
            if attempt == 2:
                raise
    raise RuntimeError('Unreachable forecast retry state.')


@lru_cache(maxsize=128)
def _fetch(longitude: float, latitude: float, today: date, bucket: int) -> tuple[dict, datetime]:
    # A bounded 30-minute cache avoids repeated upstream calls for the same point/day.
    response = _request_forecast({
        "longitude": longitude, "latitude": latitude,
        "daily": "precipitation_sum", "timezone": "Asia/Ho_Chi_Minh",
        "precipitation_unit": "mm", "forecast_days": 3, "models": "ecmwf_ifs",
    })
    data = response.json()
    _validate_data(data, today)
    return data, datetime.now(timezone.utc)


def _validate_data(data: dict, today: date) -> None:
    daily = data["daily"]
    dates = [(today + timedelta(days=i)).isoformat() for i in range(3)]
    if (data["utc_offset_seconds"] != 25200
            or data["daily_units"]["precipitation_sum"] != "mm"
            or daily["time"] != dates or len(daily["precipitation_sum"]) != 3):
        raise ValueError("Unexpected rainfall units, timezone or daily window.")
    for name, limit in (("latitude", 90), ("longitude", 180)):
        value = data[name]
        if type(value) not in (int, float) or not math.isfinite(value) or abs(value) > limit:
            raise ValueError("Invalid forecast grid coordinate.")
    # Never cache an incomplete or invalid forecast as usable rainfall.
    for value in daily["precipitation_sum"]:
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise ValueError("Missing or invalid forecast precipitation.")


def validate_forecast_day(day: date) -> None:
    today = vietnam_today()
    if not today <= day <= today + timedelta(days=2):
        raise HTTPException(status_code=422, detail={
            "code": "FORECAST_DATE_UNSUPPORTED",
            "message": "Mưa dự báo hỗ trợ hôm nay và hai ngày tiếp theo theo UTC+7. Với ngày khác, chọn nhập mưa thủ công.",
        })
    if (settings.rainfall_provider or "open_meteo") != "open_meteo":
        raise unavailable()


def _forecast(data: dict, fetched_at: datetime, longitude: float, latitude: float,
              day: date, today: date) -> RainfallForecast:
    value = data["daily"]["precipitation_sum"][(day - today).days]
    start = datetime.combine(day, time.min, VIETNAM)
    return RainfallForecast(
        longitude=longitude, latitude=latitude, prediction_date=day,
        rain_24h_mm=float(value), fetched_at=fetched_at,
        window_start=start, window_end=start + timedelta(days=1),
        grid_longitude=data["longitude"], grid_latitude=data["latitude"],
    )


def get_rainfall_forecast(longitude: float, latitude: float, day: date) -> RainfallForecast:
    validate_forecast_day(day)
    today = vietnam_today()
    try:
        data, fetched_at = _fetch(longitude, latitude, today, int(monotonic() // 1800))
        return _forecast(data, fetched_at, longitude, latitude, day, today)
    except (httpx.HTTPError, ValueError, KeyError, TypeError, IndexError):
        raise unavailable() from None


@lru_cache(maxsize=64)
def _fetch_batch(locations: tuple[tuple[float, float], ...], today: date, bucket: int):
    # Open-Meteo accepts comma-separated coordinates and returns one structure per location.
    response = _request_forecast({
        'longitude': ','.join(str(p[0]) for p in locations),
        'latitude': ','.join(str(p[1]) for p in locations),
        'daily': 'precipitation_sum', 'timezone': 'Asia/Ho_Chi_Minh',
        'precipitation_unit': 'mm', 'forecast_days': 3, 'models': 'ecmwf_ifs',
    })
    data = response.json()
    if isinstance(data, dict) and len(locations) == 1:
        data = [data]
    if not isinstance(data, list) or len(data) != len(locations):
        raise ValueError('Incomplete multi-location forecast.')
    for item in data:
        _validate_data(item, today)
    return data, datetime.now(timezone.utc)


def get_rainfall_forecasts(locations: list[dict], day: date,
                          *, on_progress: Callable[[int, int], None] | None = None) -> list[RainfallForecast]:
    validate_forecast_day(day)
    today, bucket = vietnam_today(), int(monotonic() // 1800)
    coordinates = [(p['longitude'], p['latitude']) for p in locations]
    batches = [tuple(coordinates[i:i + 50]) for i in range(0, len(coordinates), 50)]
    def fetch(batch):
        data, fetched_at = _fetch_batch(batch, today, bucket)
        return [_forecast(item, fetched_at, lon, lat, day, today)
                for (lon, lat), item in zip(batch, data, strict=True)]
    # Submit only a four-request window. Cancellation must not drain every queued
    # forecast batch or keep the caller's DB snapshot open while HTTP jobs finish.
    pool = ThreadPoolExecutor(max_workers=4)
    pending = deque(pool.submit(fetch, batch) for batch in batches[:4])
    remaining = iter(batches[4:])
    try:
        forecasts = []
        while pending:
            forecasts.extend(pending.popleft().result())
            if on_progress:
                on_progress(len(forecasts), len(locations))
            batch = next(remaining, None)
            if batch is not None:
                pending.append(pool.submit(fetch, batch))
        return forecasts
    except (httpx.HTTPError, ValueError, KeyError, TypeError, IndexError):
        raise unavailable() from None
    finally:
        for future in pending:
            future.cancel()
        pool.shutdown(wait=False, cancel_futures=True)
