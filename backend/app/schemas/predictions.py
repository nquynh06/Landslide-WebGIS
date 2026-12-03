from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class PredictionRequest(BaseModel):
    longitude: float = Field(ge=-180, le=180, allow_inf_nan=False)
    latitude: float = Field(ge=-90, le=90, allow_inf_nan=False)
    prediction_date: date
    province: str | None = Field(default=None, max_length=100)


class PredictionFeaturesRequest(BaseModel):
    longitude: float = Field(ge=-180, le=180, allow_inf_nan=False)
    latitude: float = Field(ge=-90, le=90, allow_inf_nan=False)


class PredictionStatus(BaseModel):
    status: Literal["ready", "unavailable"]
    model_configured: bool
    gis_configured: bool
    runtime_configured: bool
    analysis_radius_m: Literal[5000] = 5000
    prediction_scope: Literal["static_susceptibility_without_rainfall"] = (
        "static_susceptibility_without_rainfall"
    )
    message: str


class PredictionFeaturesOut(BaseModel):
    longitude: float
    latitude: float
    analysis_radius_m: Literal[5000] = 5000
    prediction_status: Literal["ok", "outside_aoi", "insufficient_coverage"]
    aoi_cell_count: int = Field(ge=0)
    valid_cell_count: int = Field(ge=0)
    gis_coverage: float | None = Field(default=None, ge=0, le=1, allow_inf_nan=False)
    features: dict[str, float] | None = None
    message: str


class PredictionOut(BaseModel):
    prediction_date: date
    province: str | None
    longitude: float
    latitude: float
    analysis_radius_m: Literal[5000] = 5000
    prediction_status: str
    score: float | None = Field(default=None, ge=0, le=1)
    predicted_label: Literal[0, 1] | None = None
    gis_coverage: float | None = Field(default=None, ge=0, le=1)
    prediction_scope: Literal["static_susceptibility_without_rainfall"] = (
        "static_susceptibility_without_rainfall"
    )
    message: str