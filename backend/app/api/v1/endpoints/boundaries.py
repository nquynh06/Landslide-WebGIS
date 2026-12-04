from fastapi import APIRouter, Query

from app.api.dependencies import Database
from app.repositories.boundaries import province_features, study_outline, lithology_features, location_address
from app.schemas.boundaries import ProvinceFeatureCollection, LithologyFeatureCollection, LocationAddress

router = APIRouter(prefix="/boundaries", tags=["Boundaries"])


@router.get('/location', response_model=LocationAddress)
def get_location_address(db: Database,
                         longitude: float = Query(ge=-180, le=180, allow_inf_nan=False),
                         latitude: float = Query(ge=-90, le=90, allow_inf_nan=False)):
    """Resolve the actual province/district against unsimplified administrative boundaries."""
    return location_address(db, longitude, latitude)


@router.get("/provinces", response_model=ProvinceFeatureCollection)
def list_province_boundaries(db: Database):
    """Return one dissolved GeoJSON feature for each province in the study area."""
    return province_features(db)


@router.get("/study-area", response_model=ProvinceFeatureCollection)
def get_study_outline(db: Database):
    """Return the outer display boundary of the entire study area, with holes."""
    return study_outline(db)


@router.get("/lithology", response_model=LithologyFeatureCollection)
def get_lithology_geometry(db: Database):
    """Return simplified GLiM surface lithology polygons for display only."""
    return lithology_features(db)
