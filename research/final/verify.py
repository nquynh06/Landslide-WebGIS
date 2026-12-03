"""Check the frozen LR bundle and exported weights without fitting any model."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / '.deps'), str(ROOT.parent / '.deps')]

import joblib
import numpy as np
import pandas as pd
import sklearn


def main():
    assert (ROOT / 'weights/model.joblib').is_file(), 'Final LR model is missing.'
    release = json.loads((ROOT / 'release.json').read_text(encoding='utf-8'))
    for name, expected in release['files_sha256'].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected, name
    bundle = joblib.load(ROOT / 'weights/model.joblib')
    assert bundle['name'] == 'lr', 'Expected LR, not the automatically selected RF.'
    assert bundle['sklearn_version'] == sklearn.__version__
    assert bundle['schema'] == release['schema']
    assert bundle['threshold'] == release['threshold']
    schema = json.loads((ROOT / 'weights/feature_schema.json').read_text(encoding='utf-8'))
    assert schema['selected'] == 'lr'
    assert schema['input_features'] == bundle['features'] == release['input_features']
    assert schema['analysis_radius_m'] == release['analysis_radius_m'] == 3500
    scaler, estimator = (step for _, step in bundle['pipeline'].steps)
    assert type(estimator).__name__ == 'LogisticRegression'
    assert estimator.classes_.tolist() == [0, 1]
    assert int(scaler.n_samples_seen_) == release['sample_counts']['train'] == 130
    assert list(scaler.feature_names_in_) == bundle['features']
    with (ROOT / 'weights/coefficients.csv').open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream))
    assert [row['feature'] for row in rows] == bundle['features']
    coefficients = np.array([float(row['coefficient_standardized']) for row in rows])
    means = np.array([float(row['scaler_mean']) for row in rows])
    scales = np.array([float(row['scaler_scale']) for row in rows])
    np.testing.assert_allclose(coefficients, estimator.coef_[0], rtol=0, atol=0)
    np.testing.assert_allclose(means, scaler.mean_, rtol=0, atol=0)
    np.testing.assert_allclose(scales, scaler.scale_, rtol=0, atol=0)
    assert release['intercept_standardized'] == float(estimator.intercept_[0])
    x = np.vstack([means, means + scales * .25, means - scales * .25])
    logits = ((x - means) / scales) @ coefficients + release['intercept_standardized']
    manual = 1 / (1 + np.exp(-logits))
    actual = bundle['pipeline'].predict_proba(pd.DataFrame(x, columns=bundle['features']))[:, 1]
    np.testing.assert_allclose(manual, actual, rtol=1e-13, atol=1e-15)
    sys.path.insert(0, str(ROOT / 'code'))
    from region_experiment import read_csv
    longitude = '103.68633353692273'
    latitude = '21.23539409793345'
    with tempfile.TemporaryDirectory(prefix='lr-coordinate-precision-') as directory:
        path = Path(directory) / 'query.csv'
        path.write_text('record_id,longitude,latitude,rain_24h_mm\n'
                        f'precision-check,{longitude},{latitude},0\n', encoding='utf-8')
        # These values exercise rounding that can change boundary raster cells.
        frame = read_csv(path, float_precision='round_trip')
        assert frame.longitude.iloc[0] == float(longitude), 'Coordinate precision lost in predict.'
        assert frame.latitude.iloc[0] == float(latitude), 'Coordinate precision lost in predict.'
    print('Verified frozen LR: checksums, 48 features, scaler, coefficients, threshold and scores.')


if __name__ == '__main__':
    main()
