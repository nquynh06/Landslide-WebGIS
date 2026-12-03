"""Compare PostGIS pixels with checksum-verified training sources."""
import hashlib
import json

from sqlalchemy import text

from app.core.config import settings
from app.core.feature_contract import ANALYSIS_RADIUS_M, MODEL_FEATURES, REGION_SCHEMA, RASTER_LAYERS, RASTER_SCHEMA


def model_artifacts():
    root = settings.model_bundle_path.parent
    release = json.loads((root / 'release.json').read_text(encoding='utf-8'))
    schema = json.loads((root / 'feature_schema.json').read_text(encoding='utf-8'))
    fingerprint = json.loads((root / 'postgis_fingerprint.json').read_text(encoding='utf-8'))
    expected = release['files_sha256']['weights/model.joblib']
    if (release['model'] != 'lr' or release['schema'] != REGION_SCHEMA
            or schema['input_features'] != list(MODEL_FEATURES)
            or schema['analysis_radius_m'] != ANALYSIS_RADIUS_M
            or fingerprint['gis'] != schema['gis']
            or fingerprint['model_sha256'] != expected
            or hashlib.sha256(settings.model_bundle_path.read_bytes()).hexdigest() != expected
            or hashlib.sha256((root / 'aoi.geojson').read_bytes()).hexdigest()
               != schema['gis']['sha256']['study_area_4_provinces.geojson']):
        raise ValueError('Final LR artifacts do not match the frozen release.')
    return fingerprint


def postgis_sources_match(db, fingerprint):
    gis = fingerprint['gis']
    for layer in RASTER_LAYERS:
        row = db.execute(text(f'''
            SELECT ST_Width(rast) AS width, ST_Height(rast) AS height,
                   ST_UpperLeftX(rast) AS x, ST_UpperLeftY(rast) AS y,
                   ST_ScaleX(rast) AS sx, ST_ScaleY(rast) AS sy,
                   ST_SkewX(rast) AS kx, ST_SkewY(rast) AS ky,
                   NOT EXISTS (
                       SELECT 1 FROM {RASTER_SCHEMA}.{layer} AS a
                       JOIN {RASTER_SCHEMA}.{layer} AS b ON a.ctid < b.ctid
                       WHERE ST_Relate(ST_ConvexHull(a.rast),ST_ConvexHull(b.rast),'2********')
                   ) AS no_overlap,
                   encode(sha256(array_send(ST_DumpValues(rast, 1, true))), 'hex') AS digest
            FROM (SELECT ST_Union(rast) AS rast FROM {RASTER_SCHEMA}.{layer}) AS mosaic
        ''')).mappings().one()
        if (not row['no_overlap'] or row['width'] != gis['width'] or row['height'] != gis['height']
                or [row[k] for k in ('x', 'sx', 'kx', 'y', 'ky', 'sy')] != gis['grid']
                or row['digest'] != fingerprint['pixel_sha256'][layer]):
            return False
    aoi = (settings.model_bundle_path.parent / 'aoi.geojson').read_text(encoding='utf-8')
    return bool(db.scalar(text('''
        WITH expected AS (
            SELECT ST_UnaryUnion(ST_Collect(ST_SetSRID(ST_GeomFromGeoJSON(f->'geometry'),4326))) AS geom
            FROM jsonb_array_elements(CAST(:aoi AS jsonb)->'features') AS f
        ), actual AS (
            SELECT ST_UnaryUnion(ST_Collect(geom)) AS geom FROM public.study_area_4_provinces
        )
        SELECT ST_Equals(actual.geom, expected.geom) FROM actual CROSS JOIN expected
    '''), {'aoi': aoi}))
