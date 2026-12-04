"""Read-only live verification of province scanning; writes a non-sensitive JSON report."""
import json
import logging
from pathlib import Path
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.database import SessionLocal
from fastapi.encoders import jsonable_encoder
from app.services.province_prediction import predict_provinces, _distance_m
from app.services.rainfall_forecast import vietnam_today

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    logging.getLogger('httpx').setLevel(logging.WARNING)
    start = perf_counter()
    with SessionLocal() as db:
        result = predict_provinces(db, vietnam_today(), None, 20)
    points = result['points']
    assert 0 < len(points) <= 20
    assert all(a['score'] >= b['score'] for a, b in zip(points, points[1:]))
    assert all(_distance_m(a, b) >= 7000 for i, a in enumerate(points) for b in points[i + 1:])
    assert all(len(p['features']) == 47 and p['rain_24h_mm'] >= 0 for p in points)
    result['verification_seconds'] = round(perf_counter() - start, 2)
    result = jsonable_encoder(result)
    report = Path(__file__).resolve().parents[2] / 'docs/reports/2026-12-04-province-prediction-live.json'
    report.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k != 'points'}, ensure_ascii=True), flush=True)
