from typing import Annotated
from datetime import date

from fastapi import APIRouter, Query

from app.api.dependencies import Database
from app.repositories import catalog
from app.schemas.catalog import RainfallFilter, RainfallOut, Result
from app.schemas.rainfall_forecast import RainfallForecast
from app.services.rainfall_forecast import get_rainfall_forecast

router = APIRouter(prefix="/rainfall", tags=["Rainfall"])


@router.get("/forecast", response_model=RainfallForecast)
def forecast_rainfall(
    longitude: Annotated[float, Query(ge=-180, le=180, allow_inf_nan=False)],
    latitude: Annotated[float, Query(ge=-90, le=90, allow_inf_nan=False)],
    prediction_date: date,
):
    """Daily forecast in UTC+7, separate from the observed-rainfall catalog."""
    return get_rainfall_forecast(longitude, latitude, prediction_date)


@router.get("", response_model=Result[list[RainfallOut]])
def list_rainfall(db: Database, filters: Annotated[RainfallFilter, Query()]):
    """List rainfall matching the supplied filters."""
    return {"data": catalog.rainfall(db, filters)}
