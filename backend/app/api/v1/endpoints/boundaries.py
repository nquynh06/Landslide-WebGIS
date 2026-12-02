from fastapi import APIRouter

from app.api.dependencies import Database
from app.repositories.boundaries import province_features
from app.schemas.boundaries import ProvinceFeatureCollection

router = APIRouter(prefix="/boundaries", tags=["Boundaries"])


@router.get("/provinces", response_model=ProvinceFeatureCollection)
def list_province_boundaries(db: Database):
    """Return one dissolved GeoJSON feature for each province in the study area."""
    return province_features(db)