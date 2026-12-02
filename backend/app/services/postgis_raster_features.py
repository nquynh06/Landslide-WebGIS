import math

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.feature_contract import (
    ANALYSIS_RADIUS_M,
    CATEGORICAL_LAYERS,
    MIN_GIS_COVERAGE,
    NUMERIC_LAYERS,
    RASTER_LAYERS,
    RASTER_SCHEMA,
    RASTER_SRID,
)


_RASTER_METADATA_SQL = text(
    """
    SELECT r_table_name, srid, scale_x, scale_y, num_bands, same_alignment, out_db
    FROM raster_columns
    WHERE r_table_schema = :schema
      AND r_raster_column = 'rast'
    """
)
_ALIGNMENT_CHECKS = ", ".join(
    f"""((
        SELECT ST_SameAlignment(reference.rast, comparison.rast)
        FROM {RASTER_SCHEMA}.elevation AS reference
        CROSS JOIN {RASTER_SCHEMA}.{layer} AS comparison
        LIMIT 1
    ))"""
    for layer in RASTER_LAYERS
    if layer != "elevation"
)
_RASTER_ALIGNMENT_SQL = text(
    f"SELECT bool_and(aligned) FROM (VALUES {_ALIGNMENT_CHECKS}) AS grids(aligned)"
)


def postgis_rasters_ready(db: Session) -> bool:
    has_extension = db.scalar(
        text("SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'postgis_raster')")
    )
    if not has_extension:
        return False

    metadata = {
        row.r_table_name: row
        for row in db.execute(_RASTER_METADATA_SQL, {"schema": RASTER_SCHEMA})
    }
    if set(metadata) != set(RASTER_LAYERS):
        return False
    if any(
        row.srid != RASTER_SRID
        or row.scale_x != 250
        or row.scale_y != -250
        or row.num_bands != 1
        or not row.same_alignment
        or any(row.out_db)
        for row in metadata.values()
    ):
        return False

    are_layers_aligned = db.scalar(_RASTER_ALIGNMENT_SQL)
    if not are_layers_aligned:
        return False

    has_raster_tiles = db.scalar(
        text(
            "SELECT "
            + " AND ".join(
                f"EXISTS (SELECT 1 FROM {RASTER_SCHEMA}.{layer})"
                for layer in RASTER_LAYERS
            )
        )
    )
    has_aoi_table = db.scalar(
        text("SELECT to_regclass('public.study_area_4_provinces') IS NOT NULL")
    )
    if not has_aoi_table:
        return False
    has_aoi = db.scalar(
        text(
            """
            SELECT EXISTS (
                SELECT 1
                FROM public.study_area_4_provinces
                WHERE geom IS NOT NULL
            )
            """
        )
    )
    return bool(has_raster_tiles and has_aoi)


def _point_in_aoi(db: Session, longitude: float, latitude: float) -> bool:
    return bool(
        db.scalar(
            text(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM public.study_area_4_provinces
                    WHERE ST_Intersects(
                        geom,
                        ST_SetSRID(ST_MakePoint(:longitude, :latitude), 4326)
                    )
                )
                """
            ),
            {"longitude": longitude, "latitude": latitude},
        )
    )


def _pixel_query():
    sampled_values = ",\n".join(
        f"""(
            SELECT ST_Value(r.rast, 1, p.geom)
            FROM {RASTER_SCHEMA}.{layer} AS r
            WHERE ST_Intersects(r.rast, p.geom)
            LIMIT 1
        ) AS {layer}"""
        for layer in RASTER_LAYERS
    )
    return text(
        f"""
        WITH point AS (
            SELECT ST_Transform(
                ST_SetSRID(ST_MakePoint(:longitude, :latitude), 4326),
                {RASTER_SRID}
            ) AS geom
        ),
        aoi AS (
            SELECT ST_UnaryUnion(ST_Collect(ST_Transform(geom, {RASTER_SRID}))) AS geom
            FROM public.study_area_4_provinces
        ),
        region AS (
            SELECT point.geom AS point_geom,
                   aoi.geom AS aoi_geom,
                   ST_Intersection(
                       ST_Buffer(point.geom, :radius),
                       aoi.geom
                   ) AS clip_geom
            FROM point CROSS JOIN aoi
        ),
        clipped_tiles AS (
            SELECT ST_Clip(r.rast, region.clip_geom, true) AS rast,
                   region.point_geom,
                   region.aoi_geom
            FROM {RASTER_SCHEMA}.elevation AS r
            CROSS JOIN region
            WHERE ST_Intersects(r.rast, region.clip_geom)
        ),
        pixels AS (
            SELECT p.geom
            FROM clipped_tiles AS t
            CROSS JOIN LATERAL ST_PixelAsCentroids(t.rast, 1, false)
                AS p(geom, val, x, y)
            WHERE ST_DWithin(t.point_geom, p.geom, :radius)
              AND ST_Intersects(t.aoi_geom, p.geom)
        )
        SELECT p.geom,
               {sampled_values}
        FROM pixels AS p
        """
    )


def _linear_p90(values: list[float]) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * 0.9
    lower = math.floor(position)
    upper = math.ceil(position)
    fraction = position - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def extract_region_features(
    db: Session,
    longitude: float,
    latitude: float,
    minimum_coverage: float = MIN_GIS_COVERAGE,
) -> dict:
    if not 0 < minimum_coverage <= 1:
        raise ValueError("minimum_coverage must be in (0, 1].")
    if not _point_in_aoi(db, longitude, latitude):
        return {
            "prediction_status": "outside_aoi",
            "aoi_cell_count": 0,
            "valid_cell_count": 0,
            "gis_coverage": None,
            "features": None,
        }

    rows = db.execute(
        _pixel_query(),
        {
            "longitude": longitude,
            "latitude": latitude,
            "radius": ANALYSIS_RADIUS_M,
        },
    ).mappings().all()
    valid_rows = []
    for row in rows:
        values = {layer: row[layer] for layer in RASTER_LAYERS}
        if any(
            values[layer] is None or not math.isfinite(float(values[layer]))
            for layer in NUMERIC_LAYERS
        ):
            continue
        if any(values[layer] not in codes for layer, codes in CATEGORICAL_LAYERS.items()):
            continue
        valid_rows.append(values)

    aoi_cell_count = len(rows)
    valid_cell_count = len(valid_rows)
    coverage = valid_cell_count / aoi_cell_count if aoi_cell_count else 0.0
    result = {
        "prediction_status": "insufficient_coverage",
        "aoi_cell_count": aoi_cell_count,
        "valid_cell_count": valid_cell_count,
        "gis_coverage": coverage,
        "features": None,
    }
    if not valid_rows or coverage < minimum_coverage:
        return result

    features = {}
    for layer in NUMERIC_LAYERS:
        values = [float(row[layer]) for row in valid_rows]
        features[f"{layer}_mean"] = sum(values) / len(values)
        features[f"{layer}_p90"] = _linear_p90(values)
    for layer, codes in CATEGORICAL_LAYERS.items():
        values = [row[layer] for row in valid_rows]
        for code in codes:
            features[f"{layer}_fraction_{code}"] = sum(
                value == code for value in values
            ) / valid_cell_count

    result.update(prediction_status="ok", features=features)
    return result
