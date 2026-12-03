from fastapi import APIRouter

from app.api.dependencies import Database
from app.repositories.boundaries import province_features, study_outline, lithology_features
from app.schemas.boundaries import ProvinceFeatureCollection, LithologyFeatureCollection

router = APIRouter(prefix="/boundaries", tags=["Boundaries"])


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
