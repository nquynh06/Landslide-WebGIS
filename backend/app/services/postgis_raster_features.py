import math

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.services.model_runtime import project_point

from app.core.feature_contract import (
    ANALYSIS_RADIUS_M,
    CATEGORICAL_LAYERS,
    MIN_GIS_COVERAGE,
    NUMERIC_LAYERS,
    RASTER_LAYERS,
    RASTER_SCHEMA,
    RASTER_SRID,
)


# Enumerate the common grid even when raster2pgsql omits all-NoData tiles.
_GRID_SQL = f"""
    SELECT min(ST_UpperLeftX(rast)) AS x0, max(ST_UpperLeftY(rast)) AS y0,
           max(ST_UpperLeftX(rast)+ST_Width(rast)*ST_ScaleX(rast)) AS xmax,
           min(ST_UpperLeftY(rast)+ST_Height(rast)*ST_ScaleY(rast)) AS ymin,
           min(ST_ScaleX(rast)) AS sx, min(ST_ScaleY(rast)) AS sy
    FROM {RASTER_SCHEMA}.elevation
"""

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
    if not set(RASTER_LAYERS).issubset(metadata):
        return False
    if any(
        row.srid != RASTER_SRID
        or row.scale_x != 250
        or row.scale_y != -250
        or row.num_bands != 1
        or not row.same_alignment
        or any(row.out_db)
        for name, row in metadata.items() if name in RASTER_LAYERS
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


def _point_in_aoi(db: Session, longitude: float, latitude: float,
                  projected_point: tuple[float, float] | None = None) -> bool:
    point_sql = (f'ST_SetSRID(ST_MakePoint(:grid_x,:grid_y),{RASTER_SRID})' if projected_point is not None
                 else f'ST_Transform(ST_SetSRID(ST_MakePoint(:longitude,:latitude),4326),{RASTER_SRID})')
    parameters = {'longitude': longitude, 'latitude': latitude}
    if projected_point is not None:
        parameters.update(grid_x=projected_point[0], grid_y=projected_point[1])
    return bool(db.scalar(text(f"""
        WITH point AS (
            SELECT {point_sql} AS geom
        ), aoi AS (
            SELECT ST_UnaryUnion(ST_Collect(ST_Transform(geom,{RASTER_SRID}))) AS geom
            FROM public.study_area_4_provinces
        ), grid AS ({_GRID_SQL}), cell AS (
            SELECT ST_SetSRID(ST_MakePoint(
                x0+(floor((ST_X(p.geom)-x0)/sx)+0.5)*sx,
                y0+(floor((ST_Y(p.geom)-y0)/sy)+0.5)*sy
            ),{RASTER_SRID}) AS geom
            FROM grid CROSS JOIN point AS p
            WHERE ST_X(p.geom)>=x0 AND ST_X(p.geom)<xmax
              AND ST_Y(p.geom)<=y0 AND ST_Y(p.geom)>ymin
        )
        SELECT EXISTS (
            SELECT 1 FROM point CROSS JOIN aoi CROSS JOIN cell
            WHERE ST_Intersects(aoi.geom,point.geom) AND ST_Intersects(aoi.geom,cell.geom)
        )
    """), parameters))


def _near_aoi(db: Session, longitude: float, latitude: float) -> bool:
    # Conservative WGS84 envelope avoids projecting points outside the UTM domain.
    return bool(db.scalar(text('''
        SELECT EXISTS (
            SELECT 1 FROM public.study_area_4_provinces
            WHERE ST_Expand(geom,1) && ST_SetSRID(ST_MakePoint(:longitude,:latitude),4326)
        )
    '''), {'longitude':longitude, 'latitude':latitude}))


def _pixel_query(projected: bool = False, windowed: bool = False):
    point_sql = (f'ST_SetSRID(ST_MakePoint(:grid_x,:grid_y),{RASTER_SRID})' if projected
                 else f'ST_Transform(ST_SetSRID(ST_MakePoint(:longitude,:latitude),4326),{RASTER_SRID})')
    sampled_values = ',\n'.join(
        f"""(SELECT ST_Value(r.rast,1,p.geom) FROM {RASTER_SCHEMA}.{layer} AS r
              WHERE ST_Intersects(r.rast,p.geom) LIMIT 1) AS {layer}"""
        for layer in RASTER_LAYERS
    )
    windows = ''
    if windowed:
        # Crop/decompress each intersecting tile once instead of once per pixel per layer.
        # Keep the original grid/AOI enumeration so missing tiles remain coverage failures.
        windows = ', region_window AS MATERIALIZED (SELECT ST_Expand(geom,:radius+250) AS geom FROM point)'
        windows += ''.join(f''', {layer}_window AS MATERIALIZED (
            SELECT ST_Union(ST_Clip(r.rast,w.geom,true)) AS rast
            FROM {RASTER_SCHEMA}.{layer} r CROSS JOIN region_window w
            WHERE ST_Intersects(r.rast,w.geom)
        )''' for layer in RASTER_LAYERS)
        sampled_values = ',\n'.join(
            f'(SELECT ST_Value(rast,1,p.geom) FROM {layer}_window) AS {layer}'
            for layer in RASTER_LAYERS
        )
    return text(f"""
        WITH point AS (
            SELECT {point_sql} AS geom
        ){windows}, aoi AS (
            SELECT ST_UnaryUnion(ST_Collect(ST_Transform(geom,{RASTER_SRID}))) AS geom
            FROM public.study_area_4_provinces
        ), grid AS ({_GRID_SQL}), candidates AS (
            SELECT ST_SetSRID(ST_MakePoint(x0+(c+0.5)*sx,y0+(r+0.5)*sy),{RASTER_SRID}) AS geom,
                   point.geom AS point_geom, aoi.geom AS aoi_geom
            FROM grid CROSS JOIN point CROSS JOIN aoi
            CROSS JOIN LATERAL generate_series(
                greatest(0,floor((ST_X(point.geom)-:radius-x0)/sx)::int),
                least(round((xmax-x0)/sx)::int-1,floor((ST_X(point.geom)+:radius-x0)/sx)::int)
            ) AS cols(c)
            CROSS JOIN LATERAL generate_series(
                greatest(0,floor((ST_Y(point.geom)+:radius-y0)/sy)::int),
                least(round((ymin-y0)/sy)::int-1,floor((ST_Y(point.geom)-:radius-y0)/sy)::int)
            ) AS rows(r)
        ), pixels AS (
            SELECT geom FROM candidates
            WHERE ST_DWithin(point_geom,geom,:radius) AND ST_Intersects(aoi_geom,geom)
        )
        SELECT p.geom, {sampled_values} FROM pixels AS p
    """)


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
    *,
    projected_point: tuple[float, float] | None = None,
    windowed: bool = False,
) -> dict:
    if not 0 < minimum_coverage <= 1:
        raise ValueError("minimum_coverage must be in (0, 1].")
    unsupported = {
        "prediction_status": "outside_aoi",
        "aoi_cell_count": 0,
        "valid_cell_count": 0,
        "gis_coverage": None,
        "features": None,
    }
    if not _near_aoi(db, longitude, latitude):
        return unsupported
    if projected_point is None:
        projected_point = project_point(longitude, latitude)
    if not _point_in_aoi(db, longitude, latitude, projected_point):
        return unsupported

    rows = db.execute(
        _pixel_query(projected=True, windowed=windowed),
        {
            "longitude": longitude,
            "latitude": latitude,
            "radius": ANALYSIS_RADIUS_M,
            "grid_x": projected_point[0],
            "grid_y": projected_point[1],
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
