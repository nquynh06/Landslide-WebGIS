import json

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import DistrictBoundary


def province_features(db: Session) -> dict:
    merged_geometry = func.ST_Multi(
        func.ST_Transform(
            # This endpoint serves map display only; model/AOI source geometry is unchanged.
            func.ST_SimplifyPreserveTopology(
                func.ST_UnaryUnion(func.ST_Collect(DistrictBoundary.geom)), 100,
            ),
            4326,
        )
    )
    query = (
        select(
            DistrictBoundary.province,
            func.ST_AsGeoJSON(merged_geometry).label("geometry"),
        )
        .where(
            DistrictBoundary.province.is_not(None),
            DistrictBoundary.geom.is_not(None),
        )
        .group_by(DistrictBoundary.province)
        .order_by(DistrictBoundary.province)
    )
    features = []
    for province, geometry in db.execute(query):
        features.append({
            "type": "Feature",
            "id": province,
            "geometry": json.loads(geometry),
            "properties": {"province": province},
        })
    return {"type": "FeatureCollection", "features": features}
