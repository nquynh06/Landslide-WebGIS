import json

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import DistrictBoundary, LithologyPolygon


def location_address(db: Session, longitude: float, latitude: float) -> dict:
    point = func.ST_Transform(func.ST_SetSRID(func.ST_MakePoint(longitude, latitude), 4326), 32648)
    row = db.execute(select(DistrictBoundary.province, DistrictBoundary.district)
        .where(func.ST_Covers(DistrictBoundary.geom, point))
        .order_by(DistrictBoundary.province, DistrictBoundary.id).limit(1)).first()
    return {'longitude': longitude, 'latitude': latitude,
            'province': row[0] if row else None, 'district': row[1] if row else None}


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


def study_outline(db: Session) -> dict:
    # Dissolve before simplifying so the block has no walls on province borders.
    geometry = db.scalar(select(func.ST_AsGeoJSON(func.ST_Multi(func.ST_Transform(
        func.ST_SimplifyPreserveTopology(
            func.ST_UnaryUnion(func.ST_Collect(DistrictBoundary.geom)), 100,
        ), 4326,
    )))).where(DistrictBoundary.geom.is_not(None), DistrictBoundary.province.is_not(None)))
    return {"type": "FeatureCollection", "features": [{
        "type": "Feature", "id": "study-area", "geometry": json.loads(geometry),
        "properties": {"province": "Phạm vi nghiên cứu"},
    }] if geometry else []}


def lithology_features(db: Session) -> dict:
    layer = LithologyPolygon
    geometry = func.ST_AsGeoJSON(func.ST_Multi(func.ST_Transform(
        func.ST_SimplifyPreserveTopology(func.ST_UnaryUnion(func.ST_Collect(layer.geom)), 100), 4326,
    )))
    rows = db.execute(select(layer.litho_id, layer.litho, layer.xx, geometry)
        .where(layer.geom.is_not(None)).group_by(layer.litho_id, layer.litho, layer.xx)
        .order_by(layer.litho_id, layer.litho, layer.xx))
    return {"type": "FeatureCollection", "features": [{
        "type": "Feature", "id": f"{code}/{name}/{group}", "geometry": json.loads(geom),
        "properties": {"litho_id": code, "litho": name, "xx": group},
    } for code, name, group, geom in rows]}
