"""Forecast daily precipitation; keep it separate from rainfall observations."""
from datetime import date, datetime, time, timedelta, timezone
from functools import lru_cache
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


@lru_cache(maxsize=128)
def _fetch(longitude: float, latitude: float, today: date, bucket: int) -> tuple[dict, datetime]:
    # A bounded 30-minute cache avoids repeated upstream calls for the same point/day.
    response = httpx.get(FORECAST_URL, params={
        "longitude": longitude, "latitude": latitude,
        "daily": "precipitation_sum", "timezone": "Asia/Ho_Chi_Minh",
        "precipitation_unit": "mm", "forecast_days": 3, "models": "ecmwf_ifs",
    }, timeout=10)
    response.raise_for_status()
    data = response.json()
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
    return data, datetime.now(timezone.utc)


def get_rainfall_forecast(longitude: float, latitude: float, day: date) -> RainfallForecast:
    today = vietnam_today()
    if not today <= day <= today + timedelta(days=2):
        raise HTTPException(status_code=422, detail={
            "code": "FORECAST_DATE_UNSUPPORTED",
            "message": "Mưa dự báo hỗ trợ hôm nay và hai ngày tiếp theo theo UTC+7. Với ngày khác, chọn nhập mưa thủ công.",
        })
    if (settings.rainfall_provider or "open_meteo") != "open_meteo":
        raise unavailable()
    try:
        data, fetched_at = _fetch(longitude, latitude, today, int(monotonic() // 1800))
        value = data["daily"]["precipitation_sum"][(day - today).days]
        start = datetime.combine(day, time.min, VIETNAM)
        return RainfallForecast(
            longitude=longitude, latitude=latitude, prediction_date=day,
            rain_24h_mm=float(value), fetched_at=fetched_at,
            window_start=start, window_end=start + timedelta(days=1),
            grid_longitude=data["longitude"], grid_latitude=data["latitude"],
        )
    except (httpx.HTTPError, ValueError, KeyError, TypeError, IndexError):
        raise unavailable() from None
