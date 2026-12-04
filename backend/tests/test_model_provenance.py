import hashlib
import struct
import subprocess

from fastapi import HTTPException
import pytest
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.database import engine
from app.services.regional_prediction import prediction_readiness, run_model
from app.services.postgis_raster_features import _point_in_aoi
from app.services.postgis_raster_features import _pixel_query
from app.services.model_provenance import postgis_sources_match


def test_source_check_error_disables_gis(monkeypatch):
    monkeypatch.setattr('app.services.regional_prediction.model_artifacts', lambda: {})
    monkeypatch.setattr('app.services.regional_prediction.run_model', lambda rows: [])
    monkeypatch.setattr('app.services.regional_prediction.postgis_rasters_ready', lambda db: True)
    def fail(*args):
        raise SQLAlchemyError('source query timed out')
    monkeypatch.setattr('app.services.regional_prediction.postgis_sources_match', fail)
    class Database:
        def rollback(self):
            pass
    result = prediction_readiness(Database())
    assert result['status'] == 'unavailable'
    assert result['gis_configured'] is False


def test_worker_timeout_is_explicit_503(monkeypatch):
    def fail(*args, **kwargs):
        raise subprocess.TimeoutExpired('worker', 1)
    monkeypatch.setattr('app.services.model_runtime.subprocess.run', fail)
    with pytest.raises(HTTPException) as error:
        run_model([])
    assert error.value.status_code == 503
    assert error.value.detail['code'] == 'MODEL_UNAVAILABLE'


def test_postgis_binary_array_matches_packaging_format():
    # Read-only SQL; no QGIS data or test database is imported/created.
    with engine.connect() as connection:
        actual = connection.scalar(text('''
            SELECT encode(sha256(array_send(ARRAY[[1.5::float8, NULL],[0.0, -2.0]])), 'hex')
        '''))
    binary = struct.pack('!7i', 2, 1, 701, 2, 1, 2, 1)
    binary += struct.pack('!id', 8, 1.5) + struct.pack('!i', -1)
    binary += struct.pack('!id', 8, 0) + struct.pack('!id', 8, -2)
    assert hashlib.sha256(binary).hexdigest() == actual


@pytest.mark.parametrize('east_offset,expected', [(1, False), (200, True)])
def test_boundary_point_requires_its_cell_centre_in_aoi(east_offset, expected):
    with engine.connect() as connection:
        if not connection.scalar(text("SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname='postgis_raster')")):
            pytest.skip('Install postgis_raster to run the synthetic boundary SQL check.')
        class Database:
            def scalar(self, query, parameters):
                sql = str(query).replace('public.study_area_4_provinces', 'test_aoi')
                sql = sql.replace('raster_data.elevation', 'test_elevation')
                prefix = '''WITH test_point AS (
                    SELECT ST_Transform(ST_SetSRID(ST_MakePoint(:longitude,:latitude),4326),32648) AS p
                ), test_elevation AS (
                    SELECT ST_AddBand(ST_MakeEmptyRaster(2,2,ST_X(p)-10,ST_Y(p)+10,250,-250,0,0,32648),
                                      '32BF'::text,1,0) AS rast FROM test_point
                ), test_aoi AS (
                    SELECT ST_Transform(ST_MakeEnvelope(ST_X(p)-500,ST_Y(p)-500,
                        ST_X(p)+:east_offset,ST_Y(p)+500,32648),4326) AS geom FROM test_point
                ) '''
                return connection.scalar(text(prefix + 'SELECT (' + sql + ')'),
                                         {**parameters, 'east_offset': east_offset})
        assert _point_in_aoi(Database(), 103.5, 21.5) is expected


@pytest.mark.parametrize('windowed', [False, True])
def test_pixel_grid_counts_missing_nodata_tile(windowed):
    with engine.connect() as connection:
        if not connection.scalar(text("SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname='postgis_raster')")):
            pytest.skip('Install postgis_raster for the synthetic missing-tile check.')
        sql = str(_pixel_query(windowed=windowed)).replace('public.study_area_4_provinces', 'test_aoi')
        from app.core.feature_contract import RASTER_LAYERS
        for layer in RASTER_LAYERS:
            sql = sql.replace('raster_data.' + layer, 'test_elevation')
        prefix = '''WITH test_point AS (
            SELECT ST_Transform(ST_SetSRID(ST_MakePoint(:longitude,:latitude),4326),32648) AS p
        ), test_elevation AS (
            SELECT ST_AddBand(ST_MakeEmptyRaster(1,1,ST_X(p)-125+x,ST_Y(p)+125-y,
                250,-250,0,0,32648),'32BF'::text,1,0) AS rast
            FROM test_point CROSS JOIN (VALUES(0,0),(0,250),(250,250)) AS offsets(x,y)
        ), test_aoi AS (
            SELECT ST_Transform(ST_MakeEnvelope(ST_X(p)-125,ST_Y(p)-375,
                ST_X(p)+375,ST_Y(p)+125,32648),4326) AS geom FROM test_point
        ) SELECT * FROM ('''
        rows = connection.execute(text(prefix + sql + ') AS result'),
            {'longitude':103.5, 'latitude':21.5, 'radius':500}).mappings().all()
        assert len(rows) == 4
        assert sum(r['elevation'] is None for r in rows) == 1


@pytest.mark.parametrize('tile_count,expected', [(1, True), (2, False)])
def test_duplicate_tiles_are_rejected_even_if_mosaic_matches(monkeypatch, tile_count, expected):
    monkeypatch.setattr('app.services.model_provenance.RASTER_LAYERS', ('elevation',))
    binary = struct.pack('!7i', 2, 0, 701, 2, 1, 2, 1) + struct.pack('!id', 8, 1) * 4
    fingerprint = {'gis': {'width':2,'height':2,'grid':[0,250,0,500,0,-250]},
                   'pixel_sha256': {'elevation':hashlib.sha256(binary).hexdigest()}}
    with engine.connect() as connection:
        if not connection.scalar(text("SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname='postgis_raster')")):
            pytest.skip('Install postgis_raster for the synthetic overlap check.')
        class Database:
            def execute(self, query):
                sql = str(query).replace('raster_data.elevation', 'tiles')
                prefix = '''WITH tiles AS (
                    SELECT ('(0,' || n || ')')::tid AS ctid,
                    ST_AddBand(ST_MakeEmptyRaster(2,2,0,500,250,-250,0,0,32648),
                               '32BF'::text,1,0) AS rast FROM generate_series(1,:n) AS s(n)
                ) '''
                return connection.execute(text(prefix + sql), {'n':tile_count})
            def scalar(self, *args):
                return True
        assert postgis_sources_match(Database(),fingerprint) is expected


@pytest.mark.parametrize('windowed', [False, True])
def test_projected_circle_matches_frozen_inclusive_cell_rule(windowed):
    with engine.connect() as connection:
        sql = str(_pixel_query(projected=True, windowed=windowed)).replace('public.study_area_4_provinces', 'test_aoi')
        from app.core.feature_contract import RASTER_LAYERS
        for layer in RASTER_LAYERS:
            sql = sql.replace('raster_data.' + layer, 'test_elevation')
        prefix = '''WITH test_elevation AS (
            SELECT ST_AddBand(ST_MakeEmptyRaster(29,29,351803.5372,2355140.8162,
                250,-250,0,0,32648),'32BF'::text,1,0) AS rast
        ), test_aoi AS (
            SELECT ST_Transform(ST_Envelope(rast),4326) AS geom FROM test_elevation
        ) SELECT count(*) FROM ('''
        assert connection.scalar(text(prefix + sql + ') AS points'),
            {'grid_x':355428.5372,'grid_y':2351515.8162,'radius':3500}) == 613
