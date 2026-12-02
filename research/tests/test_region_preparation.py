"""Source/date preparation tests; GIS and model fitting are mocked."""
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


@pytest.mark.parametrize('radius', [3000, 0])
def test_explicit_prepare_radius_overrides_code_default_before_gis(monkeypatch, tmp_path, radius):
    monkeypatch.setattr(experiment, 'ANALYSIS_RADIUS_M', 5000)
    monkeypatch.setattr(experiment, 'read_csv', lambda path: inventory([3000, 3500]))
    monkeypatch.setattr(experiment, 'GIS', lambda *args: pytest.fail('GIS must not open for invalid/empty radius selection'))
    with pytest.raises(ValueError, match='No inventory|ANALYSIS_RADIUS_M'):
        experiment.prepare(Namespace(input=tmp_path/'in.csv', radius_m=radius, coverage=.9, output=tmp_path/'out'))


def test_gis_directory_and_aoi_can_be_supplied_by_workflow(monkeypatch, tmp_path):
    from types import SimpleNamespace
    monkeypatch.setattr(experiment, 'GIS', lambda root, aoi: SimpleNamespace(root=root, aoi=aoi))
    gis, _ = experiment.configured_gis(Namespace(gis_dir=tmp_path/'GIS có dấu', aoi='custom.geojson'))
    assert gis.root == tmp_path/'GIS có dấu' and gis.aoi == 'custom.geojson'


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


@pytest.mark.parametrize('text,start,end,precision,eligible', [
    ('Khoảng 15 giờ 30 ngày 24/06/2018', '2018-06-24', '2018-06-24', 'day', True),
    ('Sáng09/09/2024', '2024-09-09', '2024-09-09', 'day', True),
    ('2024-02-29', '2024-02-29', '2024-02-29', 'day', True),
    ('ngày 9 tháng 9 năm 2024', '2024-09-09', '2024-09-09', 'day', True),
    ('Trong hai ngày 24–25/06/2018', '2018-06-24', '2018-06-25', 'range', False),
    ('Đêm 24 rạng sáng 25/06/2018', '2018-06-24', '2018-06-25', 'range', False),
    ('Đêm15 đến sáng16/08/2021', '2021-08-15', '2021-08-16', 'range', False),
    ('Đêm 16, rạng sáng 17/07/2026', '2026-07-16', '2026-07-17', 'range', False),
    ('Đêm 31/10 đến sáng 01/11/2021', '2021-10-31', '2021-11-01', 'range', False),
    ('28/09–01/10/2025', '2025-09-28', '2025-10-01', 'range', False),
    ('31/12/2023–01/01/2024', '2023-12-31', '2024-01-01', 'range', False),
    ('Đầu tháng 06/2022', '2022-06-01', '2022-06-30', 'month', False),
    ('Tháng 02/2024', '2024-02-01', '2024-02-29', 'month', False),
    ('Tháng 06–07/2018', '2018-06-01', '2018-07-31', 'range', False),
    ('Trong năm 2020', '2020-01-01', '2020-12-31', 'year', False),
])
def test_date_normalization_preserves_calendar_precision(text, start, end, precision, eligible):
    row = experiment.normalize_event_date(text)
    assert row['event_date_start'] == start
    assert row['event_date_end'] == end
    assert row['event_date_precision'] == precision
    assert row['event_date_status'] == 'ok'
    assert row['event_date_daily_eligible'] is eligible


@pytest.mark.parametrize('text,status', [
    ('Ghi nhận ngày 11/07/2019', 'report_time'),
    ('Đợt bão 06–17/09/2024 (thời gian báo cáo tổng hợp)', 'report_time'),
    ('Kiểm tra hiện trường chiều 11/09/2024 trong bão số 3', 'report_time'),
    ('Năm 2018 (nguồn ghi 10/1/2018)', 'needs_review'),
    ('Đợt mưa từ 20/08/2020', 'needs_review'),
    ('Đợt mưa đến 27/07/2021', 'needs_review'),
    ('Đêm 13/07/2024', 'needs_review'),
    ('23/07/2017; giờ đăng và giờ sự kiện không nhất quán', 'needs_review'),
    ('Khoảng13 giờ ngày31/07/2024 theo nội dung; trang cập nhật19/08', 'needs_review'),
    ('12/07/2020 và 17 giờ 15 ngày 24/07/2020', 'multiple_dates'),
    ('15–17/08/2020 và sáng 25/05/2022', 'multiple_dates'),
    ('17 và 31/07/2024', 'multiple_dates'),
    ('Năm 2018 và năm 2020', 'multiple_dates'),
    ('Tháng 09/2024; hiện trạng còn được ghi nhận tháng 04/2025', 'multiple_dates'),
    ('31/02/2024', 'invalid_date'),
    ('29/02/2023', 'invalid_date'),
    ('25–24/06/2018', 'invalid_date'),
    ('không rõ thời gian', 'needs_review'),
    ('', 'missing'), (None, 'missing'), (np.nan, 'missing'),
])
def test_ambiguous_or_invalid_dates_are_not_daily_labels(text, status):
    row = experiment.normalize_event_date(text)
    assert row['event_date_status'] == status
    assert row['event_date_daily_eligible'] is False
    if status in ('multiple_dates', 'invalid_date', 'missing'):
        assert row['event_date_start'] == row['event_date_end'] == ''


def test_normalizing_frame_preserves_source_and_does_not_date_controls():
    source = pd.DataFrame({'reported_time': ['Sáng 09/09/2024', '09/09/2024'],
                          'label': [1, 0]}, index=[4, 7])
    before = source.copy(deep=True)
    result = experiment.normalize_event_dates(source)
    pd.testing.assert_frame_equal(source, before)
    assert result.reported_time.equals(source.reported_time)
    assert result.index.tolist() == [4, 7]
    assert result.loc[4, 'event_date_daily_eligible']
    assert result.loc[7, 'event_date_status'] == 'not_assigned_control'
    assert result.loc[7, 'event_date_start'] == ''
    assert not result.loc[7, 'event_date_daily_eligible']
    assert experiment.normalize_event_dates(pd.DataFrame()).empty


def test_prepare_carries_dates_to_outputs_without_gis(monkeypatch, tmp_path):
    from types import SimpleNamespace

    source = inventory([500, 1000, 2000, 4000])
    source['reported_time'] = ['09/09/2024', '08–09/09/2024', 'Ghi nhận đến 09/09/2024', 'Trong năm 2020']
    for column in ['province', 'source_batch', 'label_source', 'site_id', 'event_id']:
        source[column] = ''
    source['longitude'], source['latitude'] = 103., 22.
    source_path = tmp_path / 'input.csv'
    source.to_csv(source_path, index=False, encoding='utf-8-sig')
    before = source_path.read_bytes()
    fake_gis = SimpleNamespace(to_grid=SimpleNamespace(TransformPoint=lambda x, y: (x, y, 0)),
        gt=(0, 1, 0, 0, 0, -1), block_id=lambda *args: 'mock',
        blocks=lambda *args: [], fingerprint=lambda: {})
    monkeypatch.setattr(experiment, 'ANALYSIS_RADIUS_M', 3500)
    monkeypatch.setattr(experiment, 'GIS', lambda *args: fake_gis)
    monkeypatch.setattr(experiment, 'partition', lambda frame, *args, **kwargs:
                        (frame.assign(split=list(experiment.SPLITS)), {}))
    monkeypatch.setattr(experiment, 'allocation_grid', lambda *args: None)

    def fake_extract(gis, row, *args):
        return {**row, **{name: 0. for name in experiment.REGION_FEATURES}, 'region_status': 'ok'}

    background = pd.DataFrame([fake_extract(None, dict(record_id=f'c{i}', label=0, split=split,
        cell_id=f'c{i}', block_id=f'c{i}', analysis_radius_m=3500))
        for i, split in enumerate(experiment.SPLITS)])
    monkeypatch.setattr(experiment, 'extract_region', fake_extract)
    monkeypatch.setattr(experiment, 'controls', lambda *args, **kwargs: (background, {}))
    monkeypatch.setattr(experiment, 'check_splits', lambda *args: None)
    monkeypatch.setattr(experiment, 'verify_footprints', lambda *args: {})
    monkeypatch.setattr(experiment, 'split_summary', lambda *args: {'counts': {}})
    output = tmp_path / 'processed'
    experiment.prepare(Namespace(input=source_path, known_inventory=source_path, coverage=.9, output=output))
    selected = experiment.read_csv(output / 'selected_inventory.csv')
    dataset = experiment.read_csv(output / 'dataset.csv')
    excluded = experiment.read_csv(output / 'excluded_positives.csv')
    assert len(selected) == 3 and len(dataset) == 6 and len(excluded) == 1
    assert selected.reported_time.tolist() == source.reported_time.tolist()[:3]
    assert dataset.loc[dataset.label.eq(1), 'event_date_status'].tolist() == ['ok', 'ok', 'report_time']
    assert dataset.loc[dataset.label.eq(0), 'event_date_status'].eq('not_assigned_control').all()
    assert excluded.loc[0, 'event_date_precision'] == 'year'
    manifest = json.loads((output / 'manifest.json').read_text(encoding='utf-8'))
    assert manifest['event_date_normalization']['selected_daily_eligible'] == 1
    assert manifest['event_date_normalization']['date_filter_applied'] is False
    assert manifest['input_features'] == experiment.REGION_FEATURES
    assert source_path.read_bytes() == before
