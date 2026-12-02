"""CMORPH trainer contract; fit only small synthetic fixtures, never inventory."""
from argparse import Namespace
import json
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

import region_experiment as experiment

SCHEMA = 'regional-cmorph-v1'
FEATURES = experiment.REGION_FEATURES + ['rain_24h_mm']


def training_fixture(tmp_path):
    path = tmp_path/'dataset'; path.mkdir()
    frame = pd.DataFrame({name: np.zeros(18) for name in experiment.REGION_FEATURES})
    frame['rain_24h_mm'] = np.array([0, 80, 10, 90, 20, 100, 0, 120, 5, 130, 10, 140, 0, 150, 5, 160, 10, 170], dtype=float)
    frame['label'] = [0, 1]*9
    frame['split'] = ['train']*6 + ['valid']*6 + ['test']*6
    frame['record_id'] = [f'p{i}' for i in range(18)]
    frame['cell_id'], frame['block_id'] = frame.record_id, frame.record_id
    frame['longitude'], frame['latitude'] = 103., 22.
    frame['analysis_radius_m'] = 3500
    frame['uncertainty_m'] = [np.nan, 1000]*9
    frame['rainfall_status'] = 'ok'
    frame['rainfall_time_coverage'] = 1.
    frame['rainfall_pair_id'] = [f'p{i//2*2+1}' for i in range(18)]
    spatial = dict(schema=experiment.REGION_SCHEMA, input_features=experiment.REGION_FEATURES,
        analysis_radius_m=3500, source_uncertainty_filter=dict(min_exclusive_m=0, max_exclusive_m=3500, operator='lt'),
        min_coverage=.9, seed=42, gis={}, scope='synthetic fixture', dataset_sha256='d'*64)
    manifest = dict(schema=SCHEMA, analysis_radius_m=3500, input_features=FEATURES,
        seed=42, gis={}, parent_spatial_manifest=spatial, source_dataset_sha256='d'*64,
        temporal_method='UTC+7 daily total; mean across event window')
    save_fixture(path, frame, manifest)
    return path, frame, manifest


def save_fixture(path, frame, manifest):
    frame.to_csv(path/'dataset.csv', index=False, encoding='utf-8-sig')
    manifest['dataset_sha256'] = experiment.file_hash(path/'dataset.csv')
    (path/'manifest.json').write_text(json.dumps(manifest), encoding='utf-8')


def test_trainer_fits_rain_as_48th_feature_and_exports_loadable_bundle(tmp_path):
    path, frame, manifest = training_fixture(tmp_path)
    models, reports = tmp_path/'models', tmp_path/'reports'
    experiment.train(Namespace(dataset=path, output=models, reports=reports))
    bundle = experiment.joblib.load(models/'lr.joblib')
    assert bundle['schema'] == SCHEMA and bundle['features'] == FEATURES
    scaler = bundle['pipeline'].steps[0][1]
    assert scaler.n_features_in_ == 48
    assert scaler.mean_[-1] == pytest.approx(50.)  # Train only; validation/test rain differs.
    queries = pd.DataFrame(np.zeros((2, 48)), columns=FEATURES)
    queries['rain_24h_mm'] = [0., 100.]
    scores = bundle['pipeline'].predict_proba(queries)[:, 1]
    assert scores[1] > scores[0]
    schema = json.loads((models/'feature_schema.json').read_text(encoding='utf-8'))
    assert schema['schema'] == SCHEMA and schema['input_features'] == FEATURES
    assert schema['min_coverage'] == .9 and schema['analysis_radius_m'] == 3500
    assert bundle['provenance'] == manifest
    assert (reports/'validation.json').exists() and (reports/'test.json').exists()


@pytest.mark.parametrize('invalid', ['missing', -1., np.nan, np.inf])
def test_invalid_rain_is_rejected_before_fitting(tmp_path, monkeypatch, invalid):
    path, frame, manifest = training_fixture(tmp_path)
    if invalid == 'missing':
        frame = frame.drop(columns='rain_24h_mm')
    else:
        frame.loc[0, 'rain_24h_mm'] = invalid
    save_fixture(path, frame, manifest)
    monkeypatch.setattr(experiment, 'fit_candidate', lambda *args: pytest.fail('Must reject rain before fitting'))
    with pytest.raises(ValueError, match='rain_24h_mm'):
        experiment.train(Namespace(dataset=path, output=tmp_path/'models', reports=tmp_path/'reports'))
    assert not (tmp_path/'models').exists()


def test_rain_schema_rejects_changed_feature_order_and_spatial_radius(tmp_path, monkeypatch):
    path, frame, manifest = training_fixture(tmp_path)
    monkeypatch.setattr(experiment, 'fit_candidate', lambda *args: pytest.fail('Must reject contract before fitting'))
    manifest['input_features'] = list(reversed(FEATURES))
    save_fixture(path, frame, manifest)
    with pytest.raises(ValueError, match='feature schema'):
        experiment.train(Namespace(dataset=path, output=tmp_path/'models', reports=tmp_path/'reports'))
    manifest['input_features'] = FEATURES
    manifest['parent_spatial_manifest']['analysis_radius_m'] = 5000
    save_fixture(path, frame, manifest)
    with pytest.raises(ValueError, match='spatial'):
        experiment.train(Namespace(dataset=path, output=tmp_path/'models', reports=tmp_path/'reports'))


def test_missing_parent_coverage_is_rejected_before_fitting(tmp_path, monkeypatch):
    path, frame, manifest = training_fixture(tmp_path)
    manifest['parent_spatial_manifest'].pop('min_coverage')
    save_fixture(path, frame, manifest)
    monkeypatch.setattr(experiment, 'fit_candidate', lambda *args: pytest.fail('Must reject coverage before fitting'))
    with pytest.raises(ValueError, match='coverage'):
        experiment.train(Namespace(dataset=path, output=tmp_path/'models', reports=tmp_path/'reports'))
    assert not (tmp_path/'models').exists()


def test_rain_bundle_predict_requires_valid_rain_and_uses_all_48_features(tmp_path, monkeypatch):
    _, _, manifest = training_fixture(tmp_path)
    seen = []

    class Pipeline:
        def predict_proba(self, frame):
            assert frame.columns.tolist() == FEATURES
            seen.append(float(frame.iloc[0].rain_24h_mm))
            return np.array([[.4, .6]])

    bundle = dict(schema=SCHEMA, sklearn_version=experiment.sklearn.__version__,
        features=FEATURES, threshold=.5, pipeline=Pipeline(), provenance=manifest)
    monkeypatch.setattr(experiment.joblib, 'load', lambda path: bundle)
    monkeypatch.setattr(experiment, 'GIS', lambda *args: SimpleNamespace(fingerprint=lambda: {}))
    monkeypatch.setattr(experiment, 'extract_region', lambda gis, row, coverage:
        {**row, **{name: 0. for name in experiment.REGION_FEATURES}, 'region_status': 'ok'})
    points = pd.DataFrame([dict(record_id=f'q{i}', longitude=103., latitude=22., rain_24h_mm=v)
                           for i, v in enumerate([25., 0., -1., '', np.inf, None])])
    monkeypatch.setattr(experiment, 'read_csv', lambda path: points)
    args = Namespace(model=tmp_path/'mock.joblib', input=tmp_path/'query.csv', output=tmp_path/'prediction.csv')
    experiment.predict(args)
    result = pd.read_csv(args.output)
    assert seen == [25., 0.]
    assert result.prediction_status.tolist() == ['ok', 'ok'] + ['invalid_rainfall']*4
    assert result.score.iloc[2:].isna().all()
    monkeypatch.setattr(experiment, 'read_csv', lambda path: points.drop(columns='rain_24h_mm'))
    with pytest.raises(ValueError, match='rain_24h_mm'):
        experiment.predict(args)
