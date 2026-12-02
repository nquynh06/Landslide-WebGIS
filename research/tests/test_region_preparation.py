"""Source-filter tests only; no GIS processing or model fitting."""
from argparse import Namespace
import json

import numpy as np
import pandas as pd
import pytest

import region_experiment as experiment


def inventory(values):
    return pd.DataFrame({'record_id': [f'p{i}' for i in range(len(values))],
                         'label': 1, 'uncertainty_m': values,
                         'analysis_radius_m': 5000})


def test_strict_filter_excludes_threshold_and_keeps_original_unchanged():
    source = inventory([500, 3000, 3499, 3500, 4000, 5000])
    before = source.copy(deep=True)
    selected, excluded = experiment.select_inventory(source, 3500)
    assert selected.record_id.tolist() == ['p0', 'p1', 'p2']
    assert selected.analysis_radius_m.eq(3500).all()
    assert excluded.record_id.tolist() == ['p3', 'p4', 'p5']
    assert excluded.analysis_radius_m.eq(3500).all()
    assert excluded.region_status.eq('uncertainty_at_or_above_analysis_radius').all()
    assert excluded.exclusion_stage.eq('source_uncertainty').all()
    pd.testing.assert_frame_equal(source, before)


def test_changing_radius_changes_both_selection_and_feature_radius():
    source = inventory([1000, 3000, 3500, 4000, 4500, 5000])
    small, _ = experiment.select_inventory(source, 3500)
    larger, _ = experiment.select_inventory(source, 4500)
    assert len(small) == 2 and len(larger) == 4
    assert larger.analysis_radius_m.eq(4500).all()
    assert 'p4' not in set(larger.record_id)  # Exactly 4500 m is excluded too.


def test_invalid_uncertainty_is_excluded_with_a_distinct_reason():
    source = inventory(['500', 0, -1, None, 'unknown', np.inf, 3500])
    selected, excluded = experiment.select_inventory(source, 3500)
    assert selected.record_id.tolist() == ['p0']
    assert excluded.region_status.value_counts().to_dict() == {
        'invalid_source_uncertainty': 5, 'uncertainty_at_or_above_analysis_radius': 1}
    assert len(selected) + len(excluded) == len(source)


@pytest.mark.parametrize('value', [0, -1, 499, 5001, np.nan, np.inf, None, 'abc'])
def test_invalid_configured_radius_fails_early(value):
    with pytest.raises(ValueError, match='ANALYSIS_RADIUS_M'):
        experiment.analysis_radius(value)


def test_empty_selection_stops_before_opening_gis(monkeypatch, tmp_path):
    monkeypatch.setattr(experiment, 'ANALYSIS_RADIUS_M', 3500)
    monkeypatch.setattr(experiment, 'read_csv', lambda path: inventory([3500, 5000]))

    def forbidden_gis(*args, **kwargs):
        pytest.fail('GIS must not be opened for an empty source selection.')

    monkeypatch.setattr(experiment, 'GIS', forbidden_gis)
    output = tmp_path / 'must-not-exist'
    with pytest.raises(ValueError, match='No inventory rows'):
        experiment.prepare(Namespace(input=tmp_path/'input.csv', coverage=.9, output=output))
    assert not output.exists()


def test_duplicate_or_missing_ids_are_not_silently_filtered():
    source = inventory([1000, 2000])
    source.loc[1, 'record_id'] = source.loc[0, 'record_id']
    with pytest.raises(ValueError, match='unique'):
        experiment.select_inventory(source, 3500)


def test_train_reads_dataset_radius_and_separates_reports_without_fitting(monkeypatch, tmp_path):
    dataset_dir = tmp_path / 'data'
    dataset_dir.mkdir()
    frame = pd.DataFrame({name: np.arange(6, dtype=float) for name in experiment.REGION_FEATURES})
    frame['record_id'] = [f'p{i}' for i in range(6)]
    frame['cell_id'] = frame['record_id']
    frame['block_id'] = frame['record_id']
    frame['split'] = ['train', 'train', 'valid', 'valid', 'test', 'test']
    frame['label'] = [0, 1] * 3
    frame['analysis_radius_m'] = 3500
    frame['uncertainty_m'] = [np.nan, 1000] * 3
    frame['longitude'], frame['latitude'] = 103., 22.
    path = dataset_dir / 'dataset.csv'
    frame.to_csv(path, index=False)
    manifest = dict(schema=experiment.REGION_SCHEMA, dataset_sha256=experiment.file_hash(path),
        analysis_radius_m=3500, input_features=experiment.REGION_FEATURES,
        source_uncertainty_filter=dict(min_exclusive_m=0, max_exclusive_m=3500, operator='lt'),
        seed=42, scope='synthetic test', min_coverage=.9, gis={})
    (dataset_dir / 'manifest.json').write_text(json.dumps(manifest), encoding='utf-8')

    class FakePipeline:
        def predict_proba(self, features):
            return np.array([[.8, .2], [.2, .8]])

    def fake_fit(data, features, estimator):
        assert features == experiment.REGION_FEATURES
        return FakePipeline(), .5, experiment.metrics([0, 1], [.2, .8], .5)

    monkeypatch.setattr(experiment, 'ANALYSIS_RADIUS_M', 5000)
    monkeypatch.setattr(experiment, 'fit_candidate', fake_fit)
    monkeypatch.setattr(experiment.joblib, 'dump', lambda bundle, p: p.write_text('mock artifact'))
    models, reports = tmp_path / 'models', tmp_path / 'reports'
    experiment.train(Namespace(dataset=dataset_dir, output=models, reports=reports))
    assert (models / 'model.joblib').exists()
    assert not (models / 'validation.json').exists()
    assert (reports / 'validation.json').exists() and (reports / 'test.json').exists()
    assert (reports / 'test_predictions.csv').exists()
    schema = json.loads((models / 'feature_schema.json').read_text(encoding='utf-8'))
    assert schema['analysis_radius_m'] == 3500


def test_predict_uses_saved_radius_not_current_constant_without_gis(monkeypatch, tmp_path):
    from types import SimpleNamespace

    class FakePipeline:
        def predict_proba(self, features):
            return np.array([[.4, .6]])

    bundle = dict(schema=experiment.REGION_SCHEMA, sklearn_version=experiment.sklearn.__version__,
        features=experiment.REGION_FEATURES, threshold=.5, pipeline=FakePipeline(),
        provenance=dict(analysis_radius_m=3500, min_coverage=.9, gis={}))
    monkeypatch.setattr(experiment, 'ANALYSIS_RADIUS_M', 5000)
    monkeypatch.setattr(experiment.joblib, 'load', lambda path: bundle)
    monkeypatch.setattr(experiment, 'GIS', lambda *args: SimpleNamespace(fingerprint=lambda: {}))
    monkeypatch.setattr(experiment, 'read_csv', lambda path: pd.DataFrame([
        dict(record_id='new-point', longitude=103., latitude=22.)]))

    def fake_extract(gis, source, coverage):
        assert source['analysis_radius_m'] == 3500
        return {**source, **{name: 0. for name in experiment.REGION_FEATURES}, 'region_status': 'ok'}

    monkeypatch.setattr(experiment, 'extract_region', fake_extract)
    output = tmp_path / 'prediction.csv'
    experiment.predict(Namespace(model=tmp_path/'mock.joblib', input=tmp_path/'mock.csv', output=output))
    predicted = pd.read_csv(output)
    assert predicted.loc[0, 'analysis_radius_m'] == 3500
    assert predicted.loc[0, 'score'] == pytest.approx(.6)
