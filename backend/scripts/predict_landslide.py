"""Run the trusted frozen LR pipeline; JSON enters through stdin."""
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / '.deps')]
from app.core.feature_contract import ANALYSIS_RADIUS_M, MODEL_FEATURES, REGION_SCHEMA


def main():
    from osgeo import osr
    osr.UseExceptions()
    wgs = osr.SpatialReference()
    wgs.ImportFromEPSG(4326)
    wgs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    utm = osr.SpatialReference()
    utm.ImportFromEPSG(32648)
    utm.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    projection = osr.CoordinateTransformation(wgs, utm)
    # Frozen boundary control: projection rounding determines inclusive edge cells.
    control = projection.TransformPoint(103.60661588145369, 21.259596332656518)
    if control[:2] != (355428.5372, 2351515.8162):
        raise ValueError('GDAL projection does not match the frozen training runtime.')
    request = json.load(sys.stdin)
    if request.get('operation') == 'project':
        results = []
        for point in request['rows']:
            lon, lat = point['longitude'], point['latitude']
            if (type(lon) not in (int, float) or type(lat) not in (int, float)
                    or not math.isfinite(lon) or not math.isfinite(lat)
                    or not -180 <= lon <= 180 or not -90 <= lat <= 90):
                raise ValueError('Invalid WGS84 coordinate.')
            x, y, _ = projection.TransformPoint(lon, lat)
            results.append({'x': x, 'y': y})
        print(json.dumps(results, allow_nan=False))
        return

    import joblib
    import pandas as pd
    import sklearn

    path = Path(request['model'])
    release = json.loads((path.parent / 'release.json').read_text(encoding='utf-8'))
    schema = json.loads((path.parent / 'feature_schema.json').read_text(encoding='utf-8'))
    if hashlib.sha256(path.read_bytes()).hexdigest() != release['files_sha256']['weights/model.joblib']:
        raise ValueError('Final LR checksum mismatch.')
    bundle = joblib.load(path)
    if (bundle.get('name') != 'lr' or bundle.get('schema') != REGION_SCHEMA
            or bundle.get('sklearn_version') != sklearn.__version__
            or bundle.get('features') != list(MODEL_FEATURES)
            or bundle['provenance']['analysis_radius_m'] != ANALYSIS_RADIUS_M
            or bundle['provenance']['gis'] != schema['gis']
            or bundle['threshold'] != release['threshold']):
        raise ValueError('Incompatible LR model, GIS contract or sklearn runtime.')
    rows = request['rows']
    for row in rows:
        if (set(row) != set(MODEL_FEATURES)
                or any(type(v) not in (int, float) or not math.isfinite(v) for v in row.values())
                or row['rain_24h_mm'] < 0):
            raise ValueError('Expected 48 finite features and nonnegative rainfall.')
    results = []
    if rows:
        scores = bundle['pipeline'].predict_proba(pd.DataFrame(rows, columns=MODEL_FEATURES))[:, 1]
        for score in scores:
            if not math.isfinite(score) or not 0 <= score <= 1:
                raise ValueError('Invalid LR score.')
            results.append(dict(score=float(score), predicted_label=int(score >= bundle['threshold']),
                                threshold=float(bundle['threshold'])))
    print(json.dumps(results, allow_nan=False))


if __name__ == '__main__':
    main()
