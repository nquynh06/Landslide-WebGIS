"""Rank a bounded, spatially distributed set of regions using the existing LR contract."""
from datetime import date
from collections.abc import Callable
import math
import logging

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.feature_contract import ANALYSIS_RADIUS_M, RASTER_SRID, PREDICTION_SCOPE
from app.services.model_runtime import run_model
from app.services.postgis_raster_features import extract_region_features
from app.services.rainfall_forecast import get_rainfall_forecasts, validate_forecast_day
from app.services.regional_prediction import prediction_readiness

GRID_SPACING_M = 7000
MIN_SEPARATION_M = 7000
logger = logging.getLogger(__name__)


def region_candidates(db: Session, province: str | None) -> list[dict]:
    provinces = db.scalars(text('''SELECT DISTINCT "Province" FROM public.districts_4_provinces
        WHERE geom IS NOT NULL AND "Province" IS NOT NULL ORDER BY "Province"''')).all()
    if province is not None and province not in provinces:
        raise HTTPException(422, detail={'code': 'PROVINCE_UNSUPPORTED',
            'message': 'Tỉnh không thuộc phạm vi nghiên cứu. Hãy chọn một tỉnh trong danh sách.'})
    # The same global grid is used for a single province and the combined scope.
    rows = db.execute(text(f'''
        WITH provinces AS (
            SELECT "Province" AS province, ST_UnaryUnion(ST_Collect(geom)) AS geom
            FROM public.districts_4_provinces
            WHERE geom IS NOT NULL AND "Province" IS NOT NULL
              AND (CAST(:province AS text) IS NULL OR "Province" = :province)
            GROUP BY "Province"
        ), extent AS (
            SELECT ST_Extent(geom) AS box FROM provinces
        ), grid AS (
            SELECT ST_SetSRID(ST_MakePoint(x,y),{RASTER_SRID}) AS geom
            FROM extent
            CROSS JOIN LATERAL generate_series(
                (ceil(ST_XMin(box)/:step)*:step)::int,
                (floor(ST_XMax(box)/:step)*:step)::int, :step) x
            CROSS JOIN LATERAL generate_series(
                (ceil(ST_YMin(box)/:step)*:step)::int,
                (floor(ST_YMax(box)/:step)*:step)::int, :step) y
        ), covered AS (
            SELECT DISTINCT ON (g.geom) g.geom, p.province
            FROM grid g JOIN provinces p ON ST_Covers(p.geom,g.geom)
            WHERE EXISTS (SELECT 1 FROM public.study_area_4_provinces a
                WHERE ST_Covers(a.geom,ST_Transform(g.geom,4326)))
            ORDER BY g.geom, p.province
        )
        SELECT ST_X(ST_Transform(c.geom,4326)) AS longitude,
               ST_Y(ST_Transform(c.geom,4326)) AS latitude, c.province,
               (SELECT "District" FROM public.districts_4_provinces d
                WHERE d."Province"=c.province AND ST_Covers(d.geom,c.geom)
                ORDER BY d.id LIMIT 1) AS district
        FROM covered c ORDER BY c.province, longitude, latitude
    '''), {'province': province, 'step': GRID_SPACING_M}).mappings().all()
    return [dict(row) for row in rows]


def _distance_m(a: dict, b: dict) -> float:
    lat1, lat2 = math.radians(a['latitude']), math.radians(b['latitude'])
    dlat = lat2 - lat1
    dlon = math.radians(b['longitude'] - a['longitude'])
    h = math.sin(dlat / 2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin(dlon / 2)**2
    return 6371008.8 * 2 * math.asin(min(1, math.sqrt(h)))


def select_regions(points: list[dict], limit: int) -> list[dict]:
    selected = []
    for point in sorted(points, key=lambda p: (-p['score'], p['longitude'], p['latitude'])):
        if all(_distance_m(point, other) >= MIN_SEPARATION_M for other in selected):
            selected.append(point)
            if len(selected) >= limit:
                break
    return selected


def predict_provinces(db: Session, day: date, province: str | None, limit: int,
                      *, on_progress: Callable[[dict], None] | None = None) -> dict:
    def progress(stage, percent, message, completed=0, total=0):
        if on_progress:
            on_progress(dict(stage=stage, percent=percent, message=message, completed=completed, total=total))
    progress('preparing', 0, 'Đang xác định phạm vi quét…')
    validate_forecast_day(day)
    candidates = region_candidates(db, province)
    progress('verifying', 3, 'Đang kiểm tra model và dữ liệu GIS…', total=len(candidates))
    readiness = prediction_readiness(db)
    if readiness['status'] != 'ready':
        raise HTTPException(503, detail={'code': 'MODEL_UNAVAILABLE', 'message': readiness['message']})
    # Batch GDAL projection preserves training circle-edge behavior without a process per region.
    projected = run_model([{'longitude': p['longitude'], 'latitude': p['latitude']}
                           for p in candidates], operation='project') if candidates else []
    supported = []
    progress('gis', 8, f'Đã trích xuất GIS 0/{len(candidates)} vùng', total=len(candidates))
    for index, (point, xy) in enumerate(zip(candidates, projected, strict=True), start=1):
        features = extract_region_features(db, point['longitude'], point['latitude'],
                                          projected_point=(xy['x'], xy['y']), windowed=True)
        if features['prediction_status'] == 'ok':
            supported.append({**point, **features})
        progress('gis', 8 + int(76 * index / len(candidates)),
                 f'Đã trích xuất GIS {index}/{len(candidates)} vùng', index, len(candidates))
        if index % 100 == 0 or index == len(candidates):
            logger.info('Province scan: extracted GIS for %s/%s regions.', index, len(candidates))
    points = []
    if supported:
        progress('rainfall', 85, 'Đang lấy lượng mưa dự báo…', total=len(supported))
        def rain_progress(completed, total):
            progress('rainfall', 85 + int(10 * completed / max(1, total)),
                     f'Đã lấy mưa {completed}/{total} vùng', completed, total)
        forecasts = (get_rainfall_forecasts(supported, day, on_progress=rain_progress)
                     if on_progress else get_rainfall_forecasts(supported, day))
        progress('model', 96, 'Đang chấm điểm model…', total=len(supported))
        results = run_model([{**p['features'], 'rain_24h_mm': rain.rain_24h_mm}
                             for p, rain in zip(supported, forecasts, strict=True)])
        for point, rain, result in zip(supported, forecasts, results, strict=True):
            points.append({**point, **result, 'prediction_date': day,
                'rain_24h_mm': rain.rain_24h_mm, 'rainfall_source': 'open_meteo_forecast',
                'rainfall_forecast': rain, 'analysis_radius_m': ANALYSIS_RADIUS_M,
                'prediction_scope': PREDICTION_SCOPE,
                'message': 'Thống kê GIS trong vùng 3,5 km; dùng mưa dự báo theo ngày tại tâm vùng.'})
    progress('ranking', 99, 'Đang xếp hạng và chọn các vùng điểm cao…', len(supported), len(candidates))
    return {
        'prediction_date': day, 'province': province,
        'points': [{**point, 'rank': index + 1} for index, point in enumerate(select_regions(points, limit))],
        'candidate_count': len(candidates), 'evaluated_count': len(supported),
        'skipped_count': len(candidates) - len(supported),
        'grid_spacing_m': GRID_SPACING_M, 'min_separation_m': MIN_SEPARATION_M,
        'analysis_radius_m': ANALYSIS_RADIUS_M,
        'message': 'Xếp hạng các tâm lưới 7 km đã quét, không phải cực đại trên mọi pixel. '
                   'Model dùng mưa dự báo; chất lượng với nguồn mưa này chưa được đánh giá.',
    }
