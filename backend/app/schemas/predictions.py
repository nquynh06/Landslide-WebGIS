from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.schemas.rainfall_forecast import RainfallForecast


class PredictionRequest(BaseModel):
    longitude: float = Field(ge=-180, le=180, allow_inf_nan=False)
    latitude: float = Field(ge=-90, le=90, allow_inf_nan=False)
    prediction_date: date
    rain_24h_mm: float | None = Field(default=None, ge=0, allow_inf_nan=False, strict=True)
    rainfall_source: Literal["manual", "open_meteo_forecast"] = "manual"
    province: str | None = Field(default=None, max_length=100)

    @model_validator(mode="after")
    def validate_rainfall(self):
        if self.rainfall_source == "manual" and self.rain_24h_mm is None:
            raise ValueError("rain_24h_mm is required for manual rainfall.")
        if self.rainfall_source == "open_meteo_forecast" and self.rain_24h_mm is not None:
            raise ValueError("Forecast rainfall is fetched by BE; omit rain_24h_mm.")
        return self


class PredictionFeaturesRequest(BaseModel):
    longitude: float = Field(ge=-180, le=180, allow_inf_nan=False)
    latitude: float = Field(ge=-90, le=90, allow_inf_nan=False)


class PredictionStatus(BaseModel):
    status: Literal["ready", "unavailable"]
    model_configured: bool
    gis_configured: bool
    runtime_configured: bool
    analysis_radius_m: Literal[3500] = 3500
    prediction_scope: Literal["susceptibility_with_input_rainfall"] = (
        "susceptibility_with_input_rainfall"
    )
    message: str


class PredictionFeaturesOut(BaseModel):
    longitude: float
    latitude: float
    analysis_radius_m: Literal[3500] = 3500
    prediction_status: Literal["ok", "outside_aoi", "insufficient_coverage"]
    aoi_cell_count: int = Field(ge=0)
    valid_cell_count: int = Field(ge=0)
    gis_coverage: float | None = Field(default=None, ge=0, le=1, allow_inf_nan=False)
    features: dict[str, float] | None = None
    message: str


class PredictionOut(BaseModel):
    prediction_date: date
    rain_24h_mm: float = Field(ge=0, allow_inf_nan=False, strict=True)
    rainfall_source: Literal["manual", "open_meteo_forecast"] = "manual"
    rainfall_forecast: RainfallForecast | None = None
    province: str | None
    longitude: float
    latitude: float
    analysis_radius_m: Literal[3500] = 3500
    prediction_status: str
    threshold: float | None = Field(default=None, ge=0, le=1, allow_inf_nan=False)
    score: float | None = Field(default=None, ge=0, le=1, allow_inf_nan=False)
    predicted_label: Literal[0, 1] | None = None
    gis_coverage: float | None = Field(default=None, ge=0, le=1)
    prediction_scope: Literal["susceptibility_with_input_rainfall"] = (
        "susceptibility_with_input_rainfall"
    )
    message: str
    features: dict[str, float] | None = None


class RegionPredictionRequest(BaseModel):
    prediction_date: date
    province: str | None = Field(default=None, min_length=1, max_length=100)
    limit: int = Field(default=20, ge=1, le=20, strict=True)


class RegionPredictionPoint(PredictionOut):
    rank: int = Field(ge=1, le=20)
    district: str | None = None


class RegionPredictionOut(BaseModel):
    prediction_date: date
    province: str | None
    points: list[RegionPredictionPoint]
    candidate_count: int
    evaluated_count: int
    skipped_count: int
    grid_spacing_m: int = 7000
    min_separation_m: int = 7000
    analysis_radius_m: Literal[3500] = 3500
    message: str
