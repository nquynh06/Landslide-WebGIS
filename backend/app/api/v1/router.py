from fastapi import APIRouter

from app.api.v1.endpoints import (
    alerts, boundaries, health, landslide_events, layers, lithology, predictions, rainfall,
    study_areas, susceptibility_maps,
)

router = APIRouter()
for module in (
    health, boundaries, study_areas, layers, lithology, susceptibility_maps, predictions,
    landslide_events, rainfall, alerts,
):
    router.include_router(module.router)
