"""Filter inventory by the configured radius, then prepare/train/predict regions."""
import argparse
from calendar import monthrange
from datetime import date
import json
from pathlib import Path
import re
import sys
import unicodedata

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

REGION_SCHEMA = 'regional-fixed-radius-v2'
CMORPH_SCHEMA = 'regional-cmorph-v1'
RAIN_FEATURE = 'rain_24h_mm'
SCHEMA_FEATURES = {REGION_SCHEMA: REGION_FEATURES,
                   CMORPH_SCHEMA: REGION_FEATURES + [RAIN_FEATURE]}
# Change this value only: source uncertainty must be strictly smaller than this radius.
ANALYSIS_RADIUS_M = 3500

EVENT_DATE_COLUMNS = [
    'event_date_start', 'event_date_end', 'event_date_precision',
    'event_date_status', 'event_date_daily_eligible', 'event_date_note',
]


def normalize_event_date(value):
    """Conservative calendar dates only; bounds are inclusive local dates, not times."""
    result = dict(zip(EVENT_DATE_COLUMNS, ['', '', 'unknown', 'missing', False, 'empty_reported_time']))
    if value is None or pd.isna(value) or not str(value).strip():
        return result
    text = ''.join(c for c in unicodedata.normalize('NFKD', str(value).lower())
                   if not unicodedata.combining(c)).replace('đ', 'd')
    text = re.sub('[–—−]', '-', text)
    # Parenthesised source/publication dates must not override the stated precision.
    main = re.sub(r'\([^)]*\)', '', text)
    main = re.sub(r'(\d{1,2})\s*thang\s*(\d{1,2})\s*nam\s*(\d{4})', r'\1/\2/\3', main)
    connector = r'(?:-|den|toi|rang\s*sang|,\s*rang\s*sang)\s*(?:(?:sang|trua|chieu|toi)\s*)?'
    candidates = []

    def add_match(match, kind):
        numbers = tuple(map(int, match.groups()))
        if kind == 'full_range':
            d1, m1, y1, d2, m2, y2 = numbers
            start, end = date(y1, m1, d1), date(y2, m2, d2)
            precision = 'range'
        elif kind == 'shared_year':
            d1, m1, d2, m2, year = numbers
            start, end = date(year, m1, d1), date(year, m2, d2)
            precision = 'range'
        elif kind == 'shared_month':
            d1, d2, month, year = numbers
            start, end = date(year, month, d1), date(year, month, d2)
            precision = 'range'
        elif kind in ('day', 'iso_day'):
            day, month, year = numbers if kind == 'day' else numbers[::-1]
            start = end = date(year, month, day)
            precision = 'day'
        elif kind == 'month_range':
            m1, m2, year = numbers
            start, end = date(year, m1, 1), date(year, m2, monthrange(year, m2)[1])
            precision = 'range'
        elif kind == 'month':
            month, year = numbers
            start, end = date(year, month, 1), date(year, month, monthrange(year, month)[1])
            precision = 'month'
        else:
            year, = numbers
            start, end = date(year, 1, 1), date(year, 12, 31)
            precision = 'year'
        if start > end:
            raise ValueError('Reversed date interval')
        candidates.append((start.isoformat(), end.isoformat(), precision))
        return ' ' * len(match.group())

    # Consume intervals before individual dates so "24-25/06/2018" stays an interval.
    patterns = [
        ('full_range', rf'(\d{{1,2}})/(\d{{1,2}})/(\d{{4}})\s*{connector}(\d{{1,2}})/(\d{{1,2}})/(\d{{4}})'),
        ('shared_year', rf'(\d{{1,2}})/(\d{{1,2}})\s*{connector}(\d{{1,2}})/(\d{{1,2}})/(\d{{4}})'),
        ('shared_month', rf'(\d{{1,2}})\s*{connector}(\d{{1,2}})/(\d{{1,2}})/(\d{{4}})'),
        ('day', r'(\d{1,2})/(\d{1,2})/(\d{4})'),
        ('iso_day', r'(\d{4})-(\d{2})-(\d{2})'),
        ('month_range', r'thang\s*(\d{1,2})\s*-\s*(\d{1,2})/(\d{4})'),
        ('month', r'(?:thang|dau|giua|cuoi)\s*(\d{1,2})/(\d{4})'),
        ('year', r'nam\s*(\d{4})'),
    ]
    remaining = main
    try:
        for kind, pattern in patterns:
            remaining = re.sub(r'(?<![\d/])' + pattern + r'(?![\d/])',
                               lambda match: add_match(match, kind), remaining)
    except (ValueError, OverflowError):
        result.update(event_date_status='invalid_date', event_date_note='invalid_or_reversed_calendar_date')
        return result
    if not candidates:
        result.update(event_date_status='needs_review', event_date_note='unrecognised_date_expression')
        return result
    if (len(candidates) != 1 or re.search(r'(?<!\d)(?:19|20)\d{2}(?!\d)', remaining)
            or re.search(r'\d\s+va\s+', remaining)):
        result.update(event_date_status='multiple_dates', event_date_note='multiple_or_unresolved_event_dates')
        return result
    start, end, precision = candidates[0]
    result.update(event_date_start=start, event_date_end=end, event_date_precision=precision,
                  event_date_status='ok', event_date_note='parsed_calendar_bounds')
    if re.search(r'ghi\s*nhan|kiem tra hien truong|bao cao tong hop', text):
        result.update(event_date_status='report_time', event_date_note='report_or_observation_time_not_confirmed_onset')
    elif re.search(r'khong nhat quan|can doi chieu|chua ro ngay khoi phat|cap nhat|nguon ghi', text):
        result.update(event_date_status='needs_review', event_date_note='source_time_requires_review')
    elif re.search(r'\d{1,2}/\d{1,2}', remaining):
        result.update(event_date_status='needs_review', event_date_note='additional_partial_date')
    elif precision == 'day' and re.search(r'\b(?:tu|den|truoc)\b', main):
        result.update(event_date_start='' if re.search(r'\b(?:den|truoc)\b', main) else start,
                      event_date_end='' if re.search(r'\btu\b', main) else end,
                      event_date_precision='range', event_date_status='needs_review',
                      event_date_note='open_interval')
    elif precision == 'day' and re.search(r'\bdem\s*\d', main):
        result.update(event_date_status='needs_review', event_date_note='night_may_cross_calendar_days')
    result['event_date_daily_eligible'] = (result['event_date_status'] == 'ok'
                                           and result['event_date_precision'] == 'day')
    return result


def normalize_event_dates(frame):
    """Preserve reported_time and rows; uncertain dates never become daily labels."""
    frame = frame.copy()
    if 'reported_time' not in frame:
        frame['reported_time'] = ''
    values = [normalize_event_date(value) for value in frame.reported_time]
    for column in EVENT_DATE_COLUMNS:
        frame[column] = [value[column] for value in values]
    if 'label' in frame:
        controls_mask = pd.to_numeric(frame.label, errors='coerce').eq(0)
        frame.loc[controls_mask, EVENT_DATE_COLUMNS] = [
            '', '', 'unknown', 'not_assigned_control', False, 'spatial_control_has_no_event_date']
    return frame


def read_csv(path, float_precision=None):
    return pd.read_csv(path, encoding='utf-8-sig', keep_default_na=False,
                       dtype={'record_id': str, 'site_id': str, 'event_id': str},
                       float_precision=float_precision)


def analysis_radius(value):
    try:
        radius = float(value)
    except (ValueError, TypeError):
        raise ValueError('ANALYSIS_RADIUS_M must be a number in metres.') from None
    if not np.isfinite(radius) or not 500 <= radius <= 5000:
        raise ValueError('ANALYSIS_RADIUS_M must be finite and within 500–5000 m.')
    return radius


def select_inventory(raw, radius_m):
    radius_m = analysis_radius(radius_m)
    required = {'record_id', 'label', 'uncertainty_m'}
    if not required.issubset(raw):
        raise ValueError('Inventory needs record_id, label and uncertainty_m.')
    if (raw.record_id.isna().any() or raw.record_id.astype(str).str.strip().eq('').any()
            or not raw.record_id.is_unique
            or not pd.to_numeric(raw.label, errors='coerce').eq(1).all()):
        raise ValueError('Expected unique, nonempty inventory IDs and positive labels only.')
    uncertainty = pd.to_numeric(raw.uncertainty_m, errors='coerce')
    valid = np.isfinite(uncertainty) & uncertainty.gt(0)
    accepted = valid & uncertainty.lt(radius_m)
    selected = raw.loc[accepted].copy()
    selected['analysis_radius_m'] = radius_m
    excluded = raw.loc[~accepted].copy()
    excluded['analysis_radius_m'] = radius_m
    excluded['exclusion_stage'] = 'source_uncertainty'
    excluded['region_status'] = np.where(valid.loc[~accepted],
        'uncertainty_at_or_above_analysis_radius', 'invalid_source_uncertainty')
    return selected, excluded


def configured_gis(args):
    config_path = ROOT / 'configs/default.json'
    config = json.loads(config_path.read_text(encoding='utf-8-sig'))
    directory = getattr(args, 'gis_dir', None)
    aoi = getattr(args, 'aoi', None)
    return GIS(directory if directory is not None else config_path.parent / config['gis_dir'],
               aoi if aoi is not None else config['aoi']), config


def prepare(args):
    explicit_radius = getattr(args, 'radius_m', None)
    radius_m = analysis_radius(ANALYSIS_RADIUS_M if explicit_radius is None else explicit_radius)
    source = normalize_event_dates(read_csv(args.input))
    raw, source_excluded = select_inventory(source, radius_m)
    print(f'Source filter: 0 < uncertainty_m < {radius_m:g} m; '
          f'kept {len(raw)}/{len(source)}, excluded {len(source_excluded)}.', flush=True)
    print(f'Event date statuses (selected): {raw.event_date_status.value_counts().to_dict()}; '
          f'daily eligible: {int(raw.event_date_daily_eligible.sum())}.', flush=True)
    if raw.empty:
        raise ValueError('No inventory rows satisfy the source uncertainty filter; no output written.')
    if not 0 < args.coverage <= 1:
        raise ValueError('--coverage must be in (0, 1].')
    gis, config = configured_gis(args)
    # All known events remain exclusions, even when the training source filter removes them.
    known = read_csv(args.known_inventory)
    selected_inventory = raw.copy()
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
            'analysis_radius_m', 'label', 'label_source', 'site_id', 'event_id', 'split', 'block_id',
            'reported_time'] + EVENT_DATE_COLUMNS
    sampled = pd.DataFrame([extract_region(gis, row, args.coverage, allocation)
                            for row in raw[keep].to_dict('records')])
    sampled['exclusion_stage'] = np.where(sampled.region_status.eq('ok'), '', 'regional_gis')
    positives = sampled.loc[sampled.region_status == 'ok'].copy()
    if set(positives.split) != set(SPLITS):
        raise ValueError(f'Regional pruning left an empty split: {positives.split.value_counts().to_dict()}')
    print(f'Positive statuses: {sampled.region_status.value_counts().to_dict()}', flush=True)
    background, attempts = controls(gis, positives, known, allocation, regions,
                                    coverage_min=args.coverage, seed=config['seed'])
    background = normalize_event_dates(background)
    dataset = pd.concat([positives, background], ignore_index=True)
    check_splits(dataset)
    overlaps = verify_footprints(gis, dataset)
    if not np.isfinite(dataset[REGION_FEATURES + ['analysis_radius_m']].to_numpy(float)).all():
        raise ValueError('Nonfinite regional feature after preparation.')
    args.output.mkdir(parents=True)
    path = args.output / 'dataset.csv'
    dataset.to_csv(path, encoding='utf-8-sig', index=False)
    selected_inventory.to_csv(args.output / 'selected_inventory.csv', encoding='utf-8-sig', index=False)
    excluded = pd.concat([source_excluded, sampled.loc[sampled.region_status != 'ok']], ignore_index=True)
    excluded.to_csv(args.output / 'excluded_positives.csv', encoding='utf-8-sig', index=False)
    manifest = dict(
        schema=REGION_SCHEMA, seed=config['seed'], min_coverage=args.coverage,
        analysis_radius_m=radius_m, radius_policy='fixed_configured_radius', input_features=REGION_FEATURES,
        source_uncertainty_filter=dict(min_exclusive_m=0, max_exclusive_m=radius_m, operator='lt'),
        input_path=str(args.input.resolve()), input_sha256=file_hash(args.input),
        known_inventory_path=str(args.known_inventory.resolve()),
        known_inventory_sha256=file_hash(args.known_inventory), known_exclusion_rows=len(known),
        dataset_sha256=file_hash(path), input_positives=len(source),
        after_uncertainty_filter=len(raw), source_filter_excluded=len(source_excluded),
        event_date_normalization=dict(version=1, timezone='Asia/Ho_Chi_Minh',
            bounds='inclusive local calendar dates; no clock time inferred',
            columns=EVENT_DATE_COLUMNS, date_filter_applied=False,
            selected_statuses=raw.event_date_status.value_counts().to_dict(),
            selected_daily_eligible=int(raw.event_date_daily_eligible.sum()),
            retained_positive_statuses=positives.event_date_status.value_counts().to_dict(),
            controls='undated spatial pseudo-absence; not ready for rainfall training'),
        positive_statuses=pd.concat([source_excluded.region_status, sampled.region_status]).value_counts().to_dict(),
        gis_positive_statuses=sampled.region_status.value_counts().to_dict(),
        regions=regions, summary=split_summary(dataset), cross_split_shared_aoi_cells=overlaps,
        control_attempts=attempts, controls_radius_source=f'fixed {radius_m:g} m for both classes',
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


def feature_contract(manifest):
    features = SCHEMA_FEATURES.get(manifest.get('schema'))
    if features is None or manifest.get('input_features') != features:
        raise ValueError('Unsupported regional feature schema or feature order.')
    spatial = manifest
    if manifest['schema'] == CMORPH_SCHEMA:
        spatial = manifest.get('parent_spatial_manifest', {})
        if (spatial.get('schema') != REGION_SCHEMA
                or spatial.get('input_features') != REGION_FEATURES
                or spatial.get('analysis_radius_m') != manifest.get('analysis_radius_m')
                or spatial.get('gis') != manifest.get('gis')
                or spatial.get('dataset_sha256') != manifest.get('source_dataset_sha256')):
            raise ValueError('CMORPH spatial provenance does not match its GIS parent.')
        coverage = pd.to_numeric(spatial.get('min_coverage'), errors='coerce')
        if pd.isna(coverage) or not np.isfinite(coverage) or not 0 < coverage <= 1:
            raise ValueError('CMORPH requires a valid GIS-parent min_coverage in (0, 1].')
    return features, spatial


def load_training_data(directory):
    """Validate frozen inputs without fitting or writing model artifacts."""
    dataset_path = directory / 'dataset.csv'
    manifest = json.loads((directory / 'manifest.json').read_text(encoding='utf-8'))
    if manifest.get('schema') not in SCHEMA_FEATURES or file_hash(dataset_path) != manifest['dataset_sha256']:
        raise ValueError('Frozen regional dataset schema/checksum mismatch.')
    features, spatial = feature_contract(manifest)
    radius_m = analysis_radius(manifest['analysis_radius_m'])
    frame = read_csv(dataset_path)
    if not pd.to_numeric(frame.analysis_radius_m, errors='coerce').eq(radius_m).all():
        raise ValueError(f'Expected fixed {radius_m:g} m regions and the {len(features)}-feature schema.')
    filter_spec = spatial.get('source_uncertainty_filter', {})
    if filter_spec != dict(min_exclusive_m=0, max_exclusive_m=radius_m, operator='lt'):
        raise ValueError('Dataset does not record the strict source uncertainty filter.')
    positive_uncertainty = pd.to_numeric(frame.loc[frame.label.eq(1), 'uncertainty_m'], errors='coerce')
    if not (np.isfinite(positive_uncertainty) & positive_uncertainty.gt(0) & positive_uncertainty.lt(radius_m)).all():
        raise ValueError('Positive rows do not satisfy the recorded source uncertainty filter.')
    missing = set(features) - set(frame)
    if missing:
        raise ValueError(f'Missing model features: {sorted(missing)}')
    if RAIN_FEATURE in features:
        rain = pd.to_numeric(frame[RAIN_FEATURE], errors='coerce')
        if not (np.isfinite(rain) & rain.ge(0)).all():
            raise ValueError(f'{RAIN_FEATURE} must be finite and nonnegative; missing rainfall is not zero-filled.')
    numeric = frame[features].apply(pd.to_numeric, errors='coerce')
    if not np.isfinite(numeric.to_numpy(float)).all():
        raise ValueError('Nonfinite or nonnumeric model features.')
    frame[features] = numeric
    check_splits(frame)
    for split in SPLITS:
        if set(frame.loc[frame.split == split, 'label']) != {0, 1}:
            raise ValueError(f'{split} must contain both classes.')
    return frame, manifest, features, spatial


def train(args):
    frame, manifest, features, spatial = load_training_data(args.dataset)
    radius_m = analysis_radius(manifest['analysis_radius_m'])
    schema = manifest['schema']
    args.output.mkdir(parents=True)
    args.reports.mkdir(parents=True)
    estimators = {
        'dummy': lambda: DummyClassifier(strategy='prior'),
        'lr': lambda: LogisticRegression(C=1, max_iter=2000, random_state=manifest['seed']),
        'rf': lambda: RandomForestClassifier(n_estimators=200, max_depth=10, min_samples_leaf=3,
                                              random_state=manifest['seed'], n_jobs=1),
    }
    fitted, validation = {}, {}
    for key, factory in estimators.items():
        pipeline, threshold, report = fit_candidate(frame, features, factory())
        fitted[key] = dict(pipeline=pipeline, features=features, threshold=threshold)
        validation[key] = report
        print(key, 'validation AP', round(report['average_precision'], 4), flush=True)
    selected = max(fitted, key=lambda k: validation[k]['average_precision'])
    # Persist selection before reading held-out features or computing any test scores.
    write_json(args.reports / 'validation.json', dict(selected=selected, candidates=validation,
        analysis_radius_m=radius_m, schema=schema, input_features=features,
        selection='validation average_precision; insertion order breaks ties; fixed configured radius'))
    for key, info in fitted.items():
        joblib.dump(dict(**info, schema=schema, name=key, sklearn_version=sklearn.__version__,
                         provenance=manifest), args.output / f'{key}.joblib')
    joblib.dump(dict(**fitted[selected], schema=schema, name=selected,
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
    write_json(args.reports / 'test.json', dict(selected_before_test=selected, candidates=test_reports,
        analysis_radius_m=radius_m, schema=schema, input_features=features,
        scope=manifest.get('scope', 'Regional inventory versus matched spatial pseudo-absence; observed CMORPH rainfall.'),
        dataset_sha256=manifest['dataset_sha256']))
    pd.concat(predictions, ignore_index=True).to_csv(args.reports / 'test_predictions.csv',
                                                    encoding='utf-8-sig', index=False)
    write_json(args.output / 'feature_schema.json', dict(schema=schema,
        selected=selected, input_features=fitted[selected]['features'],
        radius_policy='fixed_configured_radius', analysis_radius_m=radius_m,
        min_coverage=spatial['min_coverage'], gis=manifest['gis']))
    print('Selected before test:', selected, flush=True)
    print(json.dumps({k: v['metrics'] for k, v in test_reports.items()}), flush=True)


def predict(args):
    # Only load joblib artifacts produced by this project or otherwise trusted.
    bundle = joblib.load(args.model)
    if (bundle.get('schema') not in SCHEMA_FEATURES or bundle.get('sklearn_version') != sklearn.__version__
            or bundle.get('features') != SCHEMA_FEATURES[bundle['schema']]):
        raise ValueError('Regional bundle schema or scikit-learn version mismatch.')
    manifest = bundle['provenance']
    spatial = feature_contract(manifest)[1] if bundle['schema'] == CMORPH_SCHEMA else manifest
    needs_rain = RAIN_FEATURE in bundle['features']
    radius_m = analysis_radius(manifest['analysis_radius_m'])
    gis, _ = configured_gis(args)
    if gis.fingerprint() != manifest['gis']:
        raise ValueError('GIS fingerprint differs from the trained regional model.')
    # Preserve coordinate round trips: tiny shifts can change cells on the circle boundary.
    points = read_csv(args.input, float_precision='round_trip')
    required = {'record_id', 'longitude', 'latitude'} | ({RAIN_FEATURE} if needs_rain else set())
    if not required.issubset(points) or not points.record_id.is_unique or points.record_id.eq('').any():
        raise ValueError(f'Expected unique IDs and columns {sorted(required)}; model radius is {radius_m:g} m.')
    rows = []
    for source in points.to_dict('records'):
        try:
            if float(source.get('analysis_radius_m', radius_m)) != radius_m:
                raise ValueError(f'Only the model radius {radius_m:g} m is supported.')
            if needs_rain:
                rain = pd.to_numeric(source[RAIN_FEATURE], errors='coerce')
                if pd.isna(rain) or not np.isfinite(rain) or rain < 0:
                    row = {**source, 'region_status': 'invalid_rainfall'}
                    row['score'], row['predicted_label'] = np.nan, np.nan
                    row['prediction_status'] = row['region_status']
                    rows.append(row)
                    continue
                source[RAIN_FEATURE] = float(rain)
            row = extract_region(gis, {**source, 'analysis_radius_m': radius_m},
                                 spatial['min_coverage'])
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
    prep.add_argument('--radius-m', type=float, help='Override ANALYSIS_RADIUS_M for this prepare run.')
    prep.add_argument('--gis-dir', type=Path)
    prep.add_argument('--aoi')
    prep.add_argument('--output', type=Path, required=True)
    fit = subs.add_parser('train')
    fit.add_argument('--dataset', type=Path, required=True)
    fit.add_argument('--output', type=Path, required=True)
    fit.add_argument('--reports', type=Path, required=True)
    pred = subs.add_parser('predict')
    pred.add_argument('--input', type=Path, required=True)
    pred.add_argument('--model', type=Path, required=True)
    pred.add_argument('--output', type=Path, required=True)
    pred.add_argument('--gis-dir', type=Path)
    pred.add_argument('--aoi')
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f'Output already exists: {args.output}; choose a new version.')
    if args.command == 'train':
        if args.reports.resolve() == args.output.resolve():
            raise ValueError('--reports must be different from the model --output directory.')
        if args.reports.exists():
            raise FileExistsError(f'Reports already exist: {args.reports}; choose a new version.')
    if args.command == 'prepare':
        prepare(args)
    elif args.command == 'train':
        train(args)
    else:
        predict(args)


if __name__ == '__main__':
    main()
