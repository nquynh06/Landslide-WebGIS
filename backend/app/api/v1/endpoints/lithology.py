from typing import Annotated

from fastapi import APIRouter, Query

from app.api.dependencies import Database, ResourceId
from app.models import LithologyPolygon
from app.repositories import catalog
from app.schemas.catalog import LithologyFilter, LithologyOut, Result
from app.services.catalog import get_resource

router = APIRouter(prefix="/lithology", tags=["Lithology"])


@router.get("", response_model=Result[list[LithologyOut]])
def list_lithology(db: Database, filters: Annotated[LithologyFilter, Query()]):
    """List lithology polygons' attributes, leaving geometry to the map service."""
    return {"data": catalog.lithology(db, filters)}


@router.get(
    "/{feature_id}",
    response_model=Result[LithologyOut],
    responses={404: {"description": "Resource not found"}},
)
def get_lithology(db: Database, feature_id: ResourceId):
    """Return one lithology polygon's attributes."""
    return {"data": get_resource(db, LithologyPolygon, feature_id)}
