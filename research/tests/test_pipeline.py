import json

import numpy as np
import pandas as pd
import pytest

from landslide_research.regions import REGION_FEATURES, extract_region, verify_footprints
from osgeo import gdal, ogr, osr

from landslide_research.schema import NUMERIC, CATEGORICAL, FEATURES, make_preprocessor
from landslide_research.gis import GIS
from landslide_research.data import partition, check_splits, prepare_inventory, sample_controls
from landslide_research.model import train, evaluate, predict, load_bundle


@pytest.fixture
def tiny_gis(tmp_path):
    from landslide_research.schema import RASTERS
    sr = osr.SpatialReference()
    sr.ImportFromEPSG(32648)
    for name, filename in RASTERS.items():
        ds = gdal.GetDriverByName('GTiff').Create(str(tmp_path / filename), 12, 12, 1, gdal.GDT_Float32)
        ds.SetGeoTransform((400000, 250, 0, 2400000, 0, -250))
        ds.SetProjection(sr.ExportToWkt())
        a = np.arange(144, dtype=float).reshape(12, 12)
        if name == 'lithology':
            a[:] = 1
        if name == 'landcover':
            a[:] = 10
        a[0, 1] = -9999
        ds.GetRasterBand(1).SetNoDataValue(-9999)
        ds.GetRasterBand(1).WriteArray(a)
        ds = None
    # Deliberately exclude the last column: a raster bounding box is not the AOI.
    geom = ogr.CreateGeometryFromWkt('POLYGON ((400000 2400000,402750 2400000,402750 2397000,400000 2397000,400000 2400000))')
    driver = ogr.GetDriverByName('GeoJSON')
    ds = driver.CreateDataSource(str(tmp_path / 'aoi.geojson'))
    layer = ds.CreateLayer('aoi', sr, ogr.wkbPolygon)
    feature = ogr.Feature(layer.GetLayerDefn())
    feature.SetGeometry(geom)
    layer.CreateFeature(feature)
    ds = None
    return GIS(tmp_path, 'aoi.geojson')


def points(gis, cells):
    rows = []
    for i, (r, c) in enumerate(cells):
        x, y = gis.cell_xy(r, c)
        lon, lat, _ = gis.to_wgs.TransformPoint(x, y)
        rows.append(dict(record_id=f'p{i}', longitude=lon, latitude=lat))
    return pd.DataFrame(rows)


def test_region_uses_actual_radius_and_category_fractions(tiny_gis):
    source = points(tiny_gis, [(5, 5)]).iloc[0].to_dict()
    small = extract_region(tiny_gis, {**source, 'analysis_radius_m': 500})
    large = extract_region(tiny_gis, {**source, 'analysis_radius_m': 1000})
    assert small['region_status'] == large['region_status'] == 'ok'
    assert len(REGION_FEATURES) == 47
    assert small['valid_cell_count'] < large['valid_cell_count']
    assert small['slope_p90'] < large['slope_p90']
    assert sum(small[f'landcover_fraction_{c}'] for c in [10, 30, 40, 50, 60, 80, 90]) == 1
    assert small['landcover_fraction_10'] == 1
    assert 'uncertainty_m' not in REGION_FEATURES


def test_region_rejects_low_coverage_and_split_crossing(tiny_gis):
    source = {**points(tiny_gis, [(5, 5)]).iloc[0].to_dict(),
              'analysis_radius_m': 500, 'split': 'train'}
    allocation = np.zeros_like(tiny_gis.aoi, dtype=np.int8)
    allocation[:, 6:] = 1
    assert extract_region(tiny_gis, source, allocation=allocation)['region_status'] == 'crosses_split_boundary'
    tiny_gis.valid[:] = False
    assert extract_region(tiny_gis, source)['region_status'] == 'insufficient_coverage'
    with pytest.raises(ValueError, match='radius'):
        extract_region(tiny_gis, {**source, 'analysis_radius_m': 0})


def test_region_detects_footprint_leakage(tiny_gis):
    rows = []
    for i, split in enumerate(['train', 'valid']):
        source = {**points(tiny_gis, [(5, 5+i)]).iloc[0].to_dict(),
                  'analysis_radius_m': 500, 'split': split}
        rows.append(extract_region(tiny_gis, source))
    with pytest.raises(ValueError, match='Overlapping'):
        verify_footprints(tiny_gis, pd.DataFrame(rows))


def test_region_experiment_fits_preprocessing_on_train_only():
    from region_experiment import fit_candidate
    from sklearn.linear_model import LogisticRegression
    frame = table()
    first, _, _ = fit_candidate(frame, ['slope'], LogisticRegression())
    frame.loc[frame.split != 'train', 'slope'] += 10000
    second, _, _ = fit_candidate(frame, ['slope'], LogisticRegression())
    assert first.named_steps['standardscaler'].mean_[0] == pytest.approx(
        frame.loc[frame.split == 'train', 'slope'].mean())
    np.testing.assert_array_equal(first.named_steps['logisticregression'].coef_,
                                  second.named_steps['logisticregression'].coef_)


def test_fixed_region_training_rejects_variable_radius(tmp_path):
    from argparse import Namespace
    from region_experiment import train, REGION_SCHEMA
    from landslide_research.data import file_hash
    frame = table()
    frame['analysis_radius_m'] = 1000
    dataset = tmp_path / 'dataset.csv'
    frame.to_csv(dataset, index=False)
    (tmp_path / 'manifest.json').write_text(json.dumps(dict(
        schema=REGION_SCHEMA, dataset_sha256=file_hash(dataset),
        analysis_radius_m=5000, input_features=REGION_FEATURES)), encoding='utf-8')
    with pytest.raises(ValueError, match='fixed 5000'):
        train(Namespace(dataset=tmp_path, output=tmp_path / 'model'))
    assert not (tmp_path / 'model').exists()


def test_fixed_predict_rejects_old_variable_radius_bundle(tmp_path):
    from argparse import Namespace
    import joblib
    from region_experiment import predict
    path = tmp_path / 'old.joblib'
    joblib.dump(dict(schema='regional-radius-v1'), path)
    with pytest.raises(ValueError, match='schema'):
        predict(Namespace(model=path))


def table():
    rng = np.random.default_rng(17)
    n = 120
    df = pd.DataFrame({f: rng.normal(size=n) for f in NUMERIC})
    df['lithology'] = 1
    df['landcover'] = 10
    df['label'] = (df['slope'] + df['elevation'] > 0).astype(int)
    df['record_id'] = [f'r{i}' for i in range(n)]
    df['cell_id'] = [f'cell{i}' for i in range(n)]
    df['block_id'] = [f'block{i // 10}' for i in range(n)]
    df['split'] = ['train'] * 80 + ['valid'] * 20 + ['test'] * 20
    df['gis_status'] = 'ok'
    return df


def test_gis_crs_nodata_zero_aoi_and_bad_coordinate(tiny_gis):
    p = points(tiny_gis, [(0, 0), (0, 1), (0, 11)])
    p = pd.concat([p, pd.DataFrame([dict(record_id='bad', longitude='abc', latitude=21)])], ignore_index=True)
    out = tiny_gis.extract(p)
    assert out.loc[0, 'elevation'] == 0  # Zero is valid, not missing.
    assert out.loc[0, 'gis_status'] == 'ok'
    assert out.loc[1, 'gis_status'] == 'missing_categorical'
    assert np.isnan(out.loc[1, 'elevation'])
    assert out.loc[2, 'gis_status'] == 'outside_aoi'
    assert out.loc[3, 'gis_status'] == 'invalid_coordinate'
    assert out.loc[0, 'cell_id'] == '0:0'


def test_grid_mismatch_fails(tiny_gis):
    from landslide_research.schema import RASTERS
    ds = gdal.Open(str(tiny_gis.root / RASTERS['slope']), gdal.GA_Update)
    ds.SetGeoTransform((400010, 250, 0, 2400000, 0, -250))
    ds = None
    with pytest.raises(ValueError, match='grid'):
        GIS(tiny_gis.root, 'aoi.geojson')


def test_one_hot_37_and_train_only_statistics():
    df = table()
    df.loc[0, 'slope'] = np.nan
    prep = make_preprocessor()
    x = prep.fit_transform(df.loc[df.split == 'train', FEATURES])
    assert x.shape == (80, 37)
    assert prep.transformers_[0][1].named_steps['impute'].statistics_[1] == pytest.approx(df.loc[1:79, 'slope'].median())
    before = prep.transform(df.loc[[1], FEATURES])
    df.loc[80:, NUMERIC] = 1e9
    prep.transform(df.loc[80:, FEATURES])
    np.testing.assert_array_equal(before, prep.transform(df.loc[[1], FEATURES]))


def test_partition_links_events_and_sites_and_is_repeatable():
    df = table().drop(columns='split')
    df['site_id'] = ''
    df['event_id'] = ''
    df.loc[[0, 25], 'event_id'] = 'same-event'
    df.loc[[25, 40], 'site_id'] = 'same-site'
    a, regions = partition(df, list(df.block_id.unique()), seed=4)
    b, _ = partition(df, list(df.block_id.unique()), seed=4)
    assert a.split.tolist() == b.split.tolist()
    assert a.loc[[0, 25, 40], 'split'].nunique() == 1
    check_splits(a)
    assert set(regions['blocks']) == set(df.block_id)
    a.loc[25, 'split'] = {'train': 'test', 'test': 'train', 'valid': 'train'}[a.loc[0, 'split']]
    with pytest.raises(ValueError, match='leakage'):
        check_splits(a)


def test_controls_stay_in_partition_and_exclude_positive_cells(tiny_gis):
    p = tiny_gis.extract(points(tiny_gis, [(1, 1), (5, 5), (9, 9)]), block_size=1000)
    p['label'] = 1
    p['location_quality'] = 'point_supported'
    p['uncertainty_m'] = 100
    p, regions = partition(p, tiny_gis.blocks(1000), seed=5, block_size=1000)
    combined = sample_controls(tiny_gis, p, regions, ratio=2, buffer_m=250, seed=5)
    controls = combined[combined.label == 0]
    assert len(controls) == 6
    assert set(controls.cell_id).isdisjoint(p.cell_id)
    for row in controls.itertuples():
        assert row.split == regions['blocks'][row.block_id]
        assert np.hypot(p.x - row.x, p.y - row.y).min() >= 350
    check_splits(combined)


def test_inventory_preserves_source_and_does_not_invent_coordinates(tmp_path):
    source = tmp_path / 'raw.json'
    raw = [dict(stt=1, tinh='A', dia_diem='X', nguon=[dict(url='https://example.org')]), dict(stt=1, tinh='B')]
    source.write_text(json.dumps(raw), encoding='utf-8')
    out = prepare_inventory(source)
    assert out.record_id.is_unique
    assert out.longitude.isna().all()
    assert set(out.location_quality) == {'unresolved'}
    assert json.loads(out.loc[0, 'sources'])[0]['url'] == 'https://example.org'
    assert json.loads(source.read_text(encoding='utf-8')) == raw


def test_training_evaluation_persistence_and_abstention(tmp_path):
    df = table()
    result = train(df, tmp_path / 'run', seed=2, epochs=5, trees=10)
    assert set(result['validation']) == {'dummy', 'lr', 'rf', 'gbdt', 'mlp'}
    bundle = load_bundle(tmp_path / 'run' / 'model.joblib')
    assert len(bundle['feature_names']) == 37
    pred = predict(bundle, df[df.split == 'test'])
    assert pred.score.between(0, 1).all()
    report, _ = evaluate(bundle, df[df.split == 'test'])
    assert report['n_scored'] == 20
    assert 'average_precision' in report['metrics']
    unseen = df.iloc[[100]].copy()
    unseen['lithology'] = 20
    assert predict(bundle, unseen).iloc[0].prediction_status == 'unseen_category'
    assert pd.isna(predict(bundle, unseen).iloc[0].score)
    with pytest.raises(ValueError, match='overlap|leakage'):
        evaluate(bundle, df[df.split == 'train'].assign(split='test'))
    # Corrupting held-out labels/features cannot affect fitting or selection.
    changed = df.copy()
    changed.loc[changed.split == 'test', NUMERIC] = 1e12
    changed.loc[changed.split == 'test', 'label'] = 99
    other = train(changed, tmp_path / 'other', seed=2, epochs=5, trees=10)
    assert result['selected_model'] == other['selected_model']
    assert result['validation'] == other['validation']
    assert result['threshold'] == other['threshold']


def test_unsafe_or_incomplete_training_rejected(tmp_path):
    df = table()
    df.loc[0, 'cell_id'] = df.loc[100, 'cell_id']
    with pytest.raises(ValueError, match='leakage|duplicate'):
        train(df, tmp_path / 'bad')
    df = table()
    df.loc[df.split == 'train', 'clay'] = np.nan
    with pytest.raises(ValueError, match='clay'):
        train(df, tmp_path / 'missing')


def test_cli_end_to_end_on_fixture_not_research_accuracy(tiny_gis, tmp_path):
    from landslide_research.cli import main
    cfg = dict(gis_dir=str(tiny_gis.root), aoi='aoi.geojson', block_size_m=1000,
               seed=5, split_fractions=[.6, .2, .2], controls=dict(ratio=2, buffer_m=250),
               training=dict(epochs=3, trees=5, patience=2, max_missing=2))
    config_path = tmp_path / 'config.json'
    config_path.write_text(json.dumps(cfg), encoding='utf-8')
    p = points(tiny_gis, [(1, 1), (5, 5), (9, 9)])
    p['label'] = 1
    p['location_quality'] = 'point_supported'
    p['process_type'] = 'landslide'
    p['location_role'] = 'initiation'
    p['site_id'] = p.record_id
    p['event_id'] = p.record_id
    p['eligible_for_primary_model'] = True
    p['uncertainty_m'] = 100
    p.to_csv(tmp_path / 'points.csv', index=False)

    def call(command, source, target, *extra):
        main(['--config', str(config_path), command, '--input', str(tmp_path / source),
              '--output', str(tmp_path / target), *map(str, extra)])

    call('extract', 'points.csv', 'features.csv')
    call('split', 'features.csv', 'positive_split.csv')
    call('sample-controls', 'positive_split.csv', 'dataset.csv', '--regions', tmp_path / 'positive_split.csv.regions.json')
    call('train', 'dataset.csv', 'model')
    call('evaluate', 'dataset.csv', 'evaluation', '--model', tmp_path / 'model/model.joblib')
    call('predict', 'points.csv', 'predictions.csv', '--model', tmp_path / 'model/model.joblib')
    assert json.loads((tmp_path / 'evaluation/metrics.json').read_text())['n_total'] == 3
    assert pd.read_csv(tmp_path / 'predictions.csv').prediction_status.eq('ok').all()
    with pytest.raises(ValueError, match='already exists'):
        call('extract', 'points.csv', 'features.csv')
    edited = pd.read_csv(tmp_path / 'dataset.csv')
    edited.loc[0, 'slope'] += 1
    edited.to_csv(tmp_path / 'dataset.csv', index=False)
    with pytest.raises(ValueError, match='checksum'):
        call('train', 'dataset.csv', 'tampered-model')


def test_evaluation_normalizes_group_ids_and_freezes_test(tmp_path):
    df = table()
    df['site_id'] = ''
    df.loc[0, 'site_id'] = ' known-site '
    train(df, tmp_path / 'run', epochs=2, trees=5)
    bundle = load_bundle(tmp_path / 'run/model.joblib')
    test = df[df.split == 'test'].copy()
    test.loc[test.index[0], 'site_id'] = 'known-site'
    with pytest.raises(ValueError, match='overlap|leakage'):
        evaluate(bundle, test)
    with pytest.raises(ValueError, match='frozen|checksum'):
        evaluate(bundle, df[df.split == 'test'].iloc[:-1])


def test_real_existing_gis_values_match_direct_gdal_reads():
    from pathlib import Path
    from landslide_research.schema import RASTERS
    root = Path(__file__).resolve().parents[3] / 'QGIS' / 'ie402'
    if not root.exists():
        pytest.skip('Actual external QGIS data are not present on this machine.')
    gis = GIS(root)
    rr, cc = np.where(gis.valid)
    selected = np.linspace(0, len(rr) - 1, 7).astype(int)
    locations = list(zip(rr[selected], cc[selected]))
    result = gis.extract(points(gis, locations))
    assert result.gis_status.eq('ok').all()
    for name, filename in RASTERS.items():
        ds = gdal.Open(str(root / filename))
        for i, (r, c) in enumerate(locations):
            assert result.loc[i, name] == ds.GetRasterBand(1).ReadAsArray(int(c), int(r), 1, 1)[0, 0]
    assert result.gis_lithology_name.ne('').all()
    assert result.gis_province.notna().all()
    assert len(gis.fingerprint()['sha256']) == 15
