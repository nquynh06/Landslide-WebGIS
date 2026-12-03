from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field


class RainfallForecast(BaseModel):
    longitude: float
    latitude: float
    prediction_date: date
    rain_24h_mm: float = Field(ge=0, allow_inf_nan=False, strict=True)
    source: Literal["open_meteo_forecast"] = "open_meteo_forecast"
    provider: Literal["Open-Meteo"] = "Open-Meteo"
    weather_model: Literal["ecmwf_ifs"] = "ecmwf_ifs"
    timezone: Literal["Asia/Ho_Chi_Minh"] = "Asia/Ho_Chi_Minh"
    window_start: datetime
    window_end: datetime
    fetched_at: datetime
    grid_longitude: float
    grid_latitude: float
    spatial_aggregation: Literal["forecast_grid_cell"] = "forecast_grid_cell"
