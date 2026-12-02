"""Prepare, train and predict fixed 5 km regions using the QGIS Python runtime."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / '.deps')]

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from landslide_research.data import check_splits, file_hash, partition, split_summary, SPLITS
from landslide_research.gis import GIS
from landslide_research.model import metrics, _threshold, write_json
from landslide_research.regions import (
    REGION_FEATURES, allocation_grid, controls, extract_region, verify_footprints,
)

REGION_SCHEMA = 'regional-fixed5km-v1'
ANALYSIS_RADIUS_M = 5000


def read_csv(path):
    return pd.read_csv(path, encoding='utf-8-sig', keep_default_na=False,
                       dtype={'record_id': str, 'site_id': str, 'event_id': str})


def prepare(args):
    config_path = ROOT / 'configs/default.json'
    config = json.loads(config_path.read_text(encoding='utf-8-sig'))
    gis = GIS(config_path.parent / config['gis_dir'], config['aoi'])
    raw = read_csv(args.input)
    known = read_csv(args.known_inventory)
    radius = pd.to_numeric(raw.uncertainty_m, errors='raise')
    if not raw.record_id.is_unique or not raw.label.eq(1).all() or not (radius.gt(0) & radius.le(5000)).all():
        raise ValueError('Expected unique positive inventory with source uncertainty in (0, 5000] m.')
    # Source uncertainty remains metadata; every feature footprint is fixed at 5 km.
    raw['analysis_radius_m'] = ANALYSIS_RADIUS_M
    xy = np.array([gis.to_grid.TransformPoint(float(r.longitude), float(r.latitude))[:2]
                   for r in raw.itertuples()])
    raw['x'], raw['y'] = xy[:, 0], xy[:, 1]
    raw['cell_id'] = [f'{int((y-gis.gt[3])//gis.gt[5])}:{int((x-gis.gt[0])//gis.gt[1])}' for x, y in xy]
    raw['block_id'] = [gis.block_id(x, y, config['block_size_m']) for x, y in xy]
    raw, regions = partition(raw, gis.blocks(config['block_size_m']), seed=config['seed'],
                             block_size=config['block_size_m'], fractions=config['split_fractions'])
    allocation = allocation_grid(gis, regions)
    print('Extracting positive regions...', flush=True)
    keep = ['record_id', 'longitude', 'latitude', 'province', 'source_batch', 'uncertainty_m',
            'analysis_radius_m', 'label', 'label_source', 'site_id', 'event_id', 'split', 'block_id']
    sampled = pd.DataFrame([extract_region(gis, row, args.coverage, allocation)
                            for row in raw[keep].to_dict('records')])
    positives = sampled.loc[sampled.region_status == 'ok'].copy()
    if set(positives.split) != set(SPLITS):
        raise ValueError(f'Regional pruning left an empty split: {positives.split.value_counts().to_dict()}')
    print(f'Positive statuses: {sampled.region_status.value_counts().to_dict()}', flush=True)
    background, attempts = controls(gis, positives, known, allocation, regions,
                                    coverage_min=args.coverage, seed=config['seed'])
    dataset = pd.concat([positives, background], ignore_index=True)
    check_splits(dataset)
    overlaps = verify_footprints(gis, dataset)
    if not np.isfinite(dataset[REGION_FEATURES + ['analysis_radius_m']].to_numpy(float)).all():
        raise ValueError('Nonfinite regional feature after preparation.')
    args.output.mkdir(parents=True)
    path = args.output / 'dataset.csv'
    dataset.to_csv(path, encoding='utf-8-sig', index=False)
    sampled.loc[sampled.region_status != 'ok'].to_csv(args.output / 'excluded_positives.csv',
                                                      encoding='utf-8-sig', index=False)
    manifest = dict(
        schema=REGION_SCHEMA, seed=config['seed'], min_coverage=args.coverage,
        analysis_radius_m=ANALYSIS_RADIUS_M, radius_policy='fixed_5000m', input_features=REGION_FEATURES,
        input_path=str(args.input.resolve()), input_sha256=file_hash(args.input),
        known_inventory_path=str(args.known_inventory.resolve()),
        known_inventory_sha256=file_hash(args.known_inventory), known_exclusion_rows=len(known),
        dataset_sha256=file_hash(path), input_positives=len(raw),
        positive_statuses=sampled.region_status.value_counts().to_dict(),
        regions=regions, summary=split_summary(dataset), cross_split_shared_aoi_cells=overlaps,
        control_attempts=attempts, controls_radius_source='fixed 5000 m for both classes',
        radius_by_split_label=dataset.groupby(['split', 'label']).analysis_radius_m.agg(
            ['count', 'min', 'median', 'max']).reset_index().to_dict('records'),
        gis=gis.fingerprint(), percentile_method='linear', cell_rule='centre in circle',
        coverage_rule='complete-case valid cells / AOI cells within circle',
        scope='Exploratory reported-inventory regions versus pseudo-absence; no rainfall; '
              'site/event IDs unresolved where absent in the original inventory.',
    )
    write_json(args.output / 'manifest.json', manifest)
    print(json.dumps(manifest['summary']['counts']), flush=True)


def fit_candidate(frame, features, estimator):
    train = frame.loc[frame.split == 'train']
    valid = frame.loc[frame.split == 'valid']
    pipeline = make_pipeline(StandardScaler(), estimator)
    pipeline.fit(train[features], train.label.astype(int))
    scores = pipeline.predict_proba(valid[features])[:, 1]
    threshold = _threshold(valid.label, scores)
    return pipeline, threshold, metrics(valid.label, scores, threshold)


def train(args):
    dataset_path = args.dataset / 'dataset.csv'
    manifest = json.loads((args.dataset / 'manifest.json').read_text(encoding='utf-8'))
    if manifest['schema'] != REGION_SCHEMA or file_hash(dataset_path) != manifest['dataset_sha256']:
        raise ValueError('Frozen regional dataset schema/checksum mismatch.')
    frame = read_csv(dataset_path)
    if (manifest.get('analysis_radius_m') != ANALYSIS_RADIUS_M
            or manifest.get('input_features') != REGION_FEATURES
            or not pd.to_numeric(frame.analysis_radius_m, errors='coerce').eq(ANALYSIS_RADIUS_M).all()):
        raise ValueError('Expected fixed 5000 m regions and the 47-feature schema.')
    check_splits(frame)
    for split in SPLITS:
        if set(frame.loc[frame.split == split, 'label']) != {0, 1}:
            raise ValueError(f'{split} must contain both classes.')
    args.output.mkdir(parents=True)
    estimators = {
        'dummy': lambda: DummyClassifier(strategy='prior'),
        'lr': lambda: LogisticRegression(C=1, max_iter=2000, random_state=manifest['seed']),
        'rf': lambda: RandomForestClassifier(n_estimators=200, max_depth=10, min_samples_leaf=3,
                                              random_state=manifest['seed'], n_jobs=1),
    }
    fitted, validation = {}, {}
    for key, factory in estimators.items():
        pipeline, threshold, report = fit_candidate(frame, REGION_FEATURES, factory())
        fitted[key] = dict(pipeline=pipeline, features=REGION_FEATURES, threshold=threshold)
        validation[key] = report
        print(key, 'validation AP', round(report['average_precision'], 4), flush=True)
    selected = max(fitted, key=lambda k: validation[k]['average_precision'])
    # Persist selection before reading held-out features or computing any test scores.
    write_json(args.output / 'validation.json', dict(selected=selected, candidates=validation,
        selection='validation average_precision; insertion order breaks ties; fixed 5 km regions'))
    for key, info in fitted.items():
        joblib.dump(dict(**info, schema=REGION_SCHEMA, name=key, sklearn_version=sklearn.__version__,
                         provenance=manifest), args.output / f'{key}.joblib')
    joblib.dump(dict(**fitted[selected], schema=REGION_SCHEMA, name=selected,
                     sklearn_version=sklearn.__version__, provenance=manifest), args.output / 'model.joblib')
    test = frame.loc[frame.split == 'test'].copy()
    test_reports, predictions = {}, []
    for key, info in fitted.items():
        scores = info['pipeline'].predict_proba(test[info['features']])[:, 1]
        report = metrics(test.label, scores, info['threshold'])
        test_reports[key] = dict(metrics=report)
        pred = test[['record_id', 'label', 'analysis_radius_m', 'longitude', 'latitude']].copy()
        pred['candidate'], pred['score'] = key, scores
        predictions.append(pred)
    write_json(args.output / 'test.json', dict(selected_before_test=selected, candidates=test_reports,
        scope=manifest['scope'], dataset_sha256=manifest['dataset_sha256']))
    pd.concat(predictions, ignore_index=True).to_csv(args.output / 'test_predictions.csv',
                                                    encoding='utf-8-sig', index=False)
    write_json(args.output / 'feature_schema.json', dict(schema=REGION_SCHEMA,
        selected=selected, input_features=fitted[selected]['features'],
        radius_policy='fixed_5000m', analysis_radius_m=ANALYSIS_RADIUS_M,
        min_coverage=manifest['min_coverage'], gis=manifest['gis']))
    print('Selected before test:', selected, flush=True)
    print(json.dumps({k: v['metrics'] for k, v in test_reports.items()}), flush=True)


def predict(args):
    # Only load joblib artifacts produced by this project or otherwise trusted.
    bundle = joblib.load(args.model)
    if (bundle.get('schema') != REGION_SCHEMA or bundle.get('sklearn_version') != sklearn.__version__
            or bundle.get('features') != REGION_FEATURES
            or bundle.get('provenance', {}).get('analysis_radius_m') != ANALYSIS_RADIUS_M):
        raise ValueError('Regional bundle schema or scikit-learn version mismatch.')
    manifest = bundle['provenance']
    config_path = ROOT / 'configs/default.json'
    config = json.loads(config_path.read_text(encoding='utf-8-sig'))
    gis = GIS(config_path.parent / config['gis_dir'], config['aoi'])
    if gis.fingerprint() != manifest['gis']:
        raise ValueError('GIS fingerprint differs from the trained regional model.')
    points = read_csv(args.input)
    required = {'record_id', 'longitude', 'latitude'}
    if not required.issubset(points) or not points.record_id.is_unique or points.record_id.eq('').any():
        raise ValueError('Expected unique IDs, longitude and latitude; analysis radius is fixed at 5000 m.')
    rows = []
    for source in points.to_dict('records'):
        try:
            if float(source.get('analysis_radius_m', ANALYSIS_RADIUS_M)) != ANALYSIS_RADIUS_M:
                raise ValueError('Only a 5000 m analysis radius is supported.')
            row = extract_region(gis, {**source, 'analysis_radius_m': ANALYSIS_RADIUS_M},
                                 manifest['min_coverage'])
        except (ValueError, TypeError, RuntimeError):
            row = {**source, 'region_status': 'invalid_coordinate_or_radius'}
        row['score'], row['predicted_label'] = np.nan, np.nan
        if row['region_status'] == 'ok':
            row['score'] = float(bundle['pipeline'].predict_proba(pd.DataFrame([row])[bundle['features']])[0, 1])
            row['predicted_label'] = int(row['score'] >= bundle['threshold'])
        row['prediction_status'] = row['region_status']
        rows.append(row)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(args.output, encoding='utf-8-sig', index=False)
    print(pd.Series([r['region_status'] for r in rows]).value_counts().to_dict(), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='command', required=True)
    prep = subs.add_parser('prepare')
    prep.add_argument('--input', type=Path, default=ROOT / 'data/interim/inventory_5km_cleaned.csv')
    prep.add_argument('--known-inventory', type=Path, default=ROOT.parent.parent /
                      'outputs/20261201-resume/inventory_all503_geolocation_working.csv')
    prep.add_argument('--coverage', type=float, default=.9)
    prep.add_argument('--output', type=Path, required=True)
    fit = subs.add_parser('train')
    fit.add_argument('--dataset', type=Path, required=True)
    fit.add_argument('--output', type=Path, required=True)
    pred = subs.add_parser('predict')
    pred.add_argument('--input', type=Path, required=True)
    pred.add_argument('--model', type=Path, required=True)
    pred.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f'Output already exists: {args.output}; choose a new version.')
    if args.command == 'prepare':
        prepare(args)
    elif args.command == 'train':
        train(args)
    else:
        predict(args)


if __name__ == '__main__':
    main()
