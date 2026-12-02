"""Augment reviewed regional GIS data with CMORPH rainfall; never train models.

Run using QGIS Python, which supplies GDAL, NumPy, pyproj and Shapely.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
import random
import threading
import time
import uuid
import zipfile

import numpy as np
from osgeo import gdal
from pyproj import Transformer
import requests
from shapely.geometry import Point, Polygon

gdal.UseExceptions()
ROOT = Path(__file__).resolve().parent
UTC = timezone.utc
VIETNAM = timezone(timedelta(hours=7))
SOURCE = 'https://osdf-director.osg-htc.org/ncar/gdex/d502002/cmorph_v1.0/30min/8km'
SCHEMA = 'regional-cmorph-v1'
RAIN_FEATURE = 'rain_24h_mm'


def local_day_hours(day):
    start = datetime.combine(day, datetime.min.time(), VIETNAM).astimezone(UTC)
    return [start + timedelta(hours=i) for i in range(24)]


def weighted_rates(values, weights):
    values, weights = np.asarray(values, float), np.asarray(weights, float)
    if weights.ndim != 1 or values.shape[-1] != len(weights):
        raise ValueError('Rainfall cells and weights do not match.')
    if not np.isfinite(weights).all() or (weights <= 0).any() or not np.isclose(weights.sum(), 1):
        raise ValueError('Area weights must be positive and sum to one.')
    return values @ weights


def daily_total(times, rates, day):
    """Integrate complete, unique 30-minute steps; missing cells remain missing."""
    rates = np.asarray(rates, float)
    if rates.ndim != 2 or len(times) != len(rates):
        raise ValueError('Expected one rate vector per timestamp.')
    if any(t.tzinfo is None for t in times):
        raise ValueError('Timezone-aware CMORPH timestamps required.')
    if len(set(times)) != len(times):
        raise ValueError('duplicate CMORPH timestamps')
    start = local_day_hours(day)[0]
    expected = [start + timedelta(minutes=30*i) for i in range(48)]
    lookup = dict(zip(times, rates))
    aligned = np.array([lookup.get(t, np.full(rates.shape[1], np.nan)) for t in expected])
    valid = np.isfinite(aligned) & (aligned >= 0)
    coverage = valid.mean(axis=0)
    totals = np.sum(np.where(valid, aligned, 0), axis=0) * .5
    totals[coverage != 1] = np.nan
    return totals, coverage


def date_window(start, end):
    start, end = date.fromisoformat(start), date.fromisoformat(end)
    if start > end:
        raise ValueError('reversed event date window')
    return [start + timedelta(days=i) for i in range((end-start).days+1)]


def window_mean(values, start, end):
    daily = [values.get(d.isoformat(), np.nan) for d in date_window(start, end)]
    return float(np.mean(daily)) if np.isfinite(daily).all() else float('nan')


def pair_rows(rows, excluded_ids, seed):
    """Assign rainfall windows only; preserve the original event date columns."""
    paired, excluded = [], []
    if len({r['record_id'] for r in rows}) != len(rows):
        raise ValueError('Duplicate source record_id.')
    if any(str(r['label']) not in {'0', '1'} for r in rows):
        raise ValueError('Expected binary labels.')
    rng = random.Random(seed)
    for split in sorted({r['split'] for r in rows}):
        positives, controls = [], []
        for old in sorted((r for r in rows if r['split'] == split), key=lambda r: r['record_id']):
            row = old.copy()
            if str(row['label']) == '0':
                controls.append(row)
                continue
            valid = (row['record_id'] not in excluded_ids
                     and row.get('event_date_start') and row.get('event_date_end')
                     and (row.get('event_date_status') == 'ok'
                          or row.get('date_review_status') == 'source_checked_month_only'))
            if valid:
                date_window(row['event_date_start'], row['event_date_end'])
                positives.append(row)
            else:
                row['rainfall_status'] = 'excluded_event_time'
                excluded.append(row)
        if len(controls) < len(positives):
            raise ValueError(f'{split}: insufficient spatial controls for one-to-one pairing.')
        rng.shuffle(controls)
        for positive, control in zip(positives, controls):
            for row in [positive, control]:
                row.update(rainfall_pair_id=positive['record_id'],
                           rainfall_date_start=positive['event_date_start'],
                           rainfall_date_end=positive['event_date_end'],
                           rainfall_date_method='event_window' if str(row['label']) == '1' else 'matched_positive_window')
                paired.append(row)
        for control in controls[len(positives):]:
            control['rainfall_status'] = 'unused_control_after_temporal_exclusion'
            excluded.append(control)
    return paired, excluded


def circle_weights(lon, lat, radius, transform, shape):
    """Intersect the existing UTM48 metre-radius circle with native CMORPH cells."""
    if not math.isfinite(radius) or radius <= 0:
        raise ValueError('Positive finite radius required.')
    x0, dx, rx, y0, ry, dy = transform
    if dx <= 0 or dy >= 0 or rx or ry:
        raise ValueError('Expected a north-up longitude/latitude CMORPH grid.')
    to_utm = Transformer.from_crs(4326, 32648, always_xy=True)
    to_geo = Transformer.from_crs(32648, 4326, always_xy=True)
    x, y = to_utm.transform(lon, lat)
    circle = Point(x, y).buffer(radius, quad_segs=64)
    minx, miny, maxx, maxy = circle.bounds
    corners = [to_geo.transform(a, b) for a in [minx, maxx] for b in [miny, maxy]]
    cols = [math.floor((a-x0)/dx) for a, _ in corners]
    rws = [math.floor((b-y0)/dy) for _, b in corners]
    cells = []
    for r in range(max(0, min(rws)-1), min(shape[0], max(rws)+2)):
        for c in range(max(0, min(cols)-1), min(shape[1], max(cols)+2)):
            cell = Polygon([to_utm.transform(a, b) for a, b in [
                (x0+c*dx, y0+r*dy), (x0+(c+1)*dx, y0+r*dy),
                (x0+(c+1)*dx, y0+(r+1)*dy), (x0+c*dx, y0+(r+1)*dy)]])
            area = circle.intersection(cell).area
            if area > 0:
                cells.append((r, c, area))
    total = sum(w for _, _, w in cells)
    if not total or total/circle.area < .99999:
        raise ValueError('CMORPH subset does not cover the whole regional circle.')
    return [(r, c, w/total) for r, c, w in cells]


def read_hour(path, expected_hour=None, bounds=None):
    """Read packed full files and unpacked NCSS subsets using their CF metadata."""
    if Path(path).suffix == '.npz':
        with np.load(path, allow_pickle=False) as subset:
            times = [datetime.fromtimestamp(float(t), UTC) for t in subset['times']]
            if expected_hour is not None and times != [expected_hour, expected_hour+timedelta(minutes=30)]:
                raise ValueError('Cached CMORPH timestamps do not match the requested hour.')
            return times, subset['values'], tuple(subset['transform'])
    # The Windows NetCDF library cannot open this workspace's accented path.
    memory_path = '/vsimem/cmorph-'+uuid.uuid4().hex+'.nc'
    gdal.FileFromMemBuffer(memory_path, Path(path).read_bytes())
    ds = None
    try:
        ds = gdal.Open(f'NETCDF:"{memory_path}":cmorph')
        return _read_hour_dataset(ds, expected_hour, bounds)
    finally:
        ds = None
        gdal.Unlink(memory_path)


def _read_hour_dataset(ds, expected_hour, bounds):
    md = ds.GetMetadata()
    if md.get('cmorph#units') not in {'mm/hr', 'mm/hour', 'mm h-1'}:
        raise ValueError('Unexpected CMORPH precipitation units.')
    if md.get('time#units') != 'seconds since 1970-01-01 00:00:00 0:00':
        raise ValueError('Unexpected CMORPH time epoch.')
    if md.get('NC_GLOBAL#time_coverage_resolution') != 'PT30M' or ds.RasterCount != 2:
        raise ValueError('Expected two half-hour CMORPH steps per hour.')
    gt = ds.GetGeoTransform()
    xoff, yoff, width, height = 0, 0, ds.RasterXSize, ds.RasterYSize
    if bounds is not None:
        west, south, east, north = bounds
        xoff = max(0, math.floor((west-gt[0])/gt[1]))
        xend = min(width, math.ceil((east-gt[0])/gt[1]))
        yoff = max(0, math.floor((north-gt[3])/gt[5]))
        yend = min(height, math.ceil((south-gt[3])/gt[5]))
        width, height = xend-xoff, yend-yoff
        if width <= 0 or height <= 0:
            raise ValueError('Requested subset lies outside CMORPH grid.')
        gt = (gt[0]+xoff*gt[1], gt[1], gt[2], gt[3]+yoff*gt[5], gt[4], gt[5])
    times, values = [], []
    for i in range(1, 3):
        band = ds.GetRasterBand(i)
        times.append(datetime.fromtimestamp(float(band.GetMetadata()['NETCDF_DIM_time']), UTC))
        raw = band.ReadAsArray(xoff, yoff, width, height).astype(float)
        valid = np.isfinite(raw) & (raw >= 0)
        missing = band.GetNoDataValue()
        if missing is not None:
            valid &= raw != missing
        scale = band.GetScale()
        offset = band.GetOffset()
        values.append(np.where(valid, raw*(scale if scale is not None else 1) + (offset or 0), np.nan))
    if times[1]-times[0] != timedelta(minutes=30) or (expected_hour is not None and times[0] != expected_hour):
        raise ValueError('CMORPH file timestamps do not match the requested hour.')
    return times, np.array(values), gt


def decode_hour(cache, hour, path, record, bounds):
    """Quarantine a broken download/cache and refetch at most once."""
    for attempt in range(2):
        try:
            times, values, transform = read_hour(path, hour, bounds)
            return path, record, times, values, transform
        except (OSError, ValueError, RuntimeError, KeyError, EOFError, zipfile.BadZipFile):
            if path.exists():
                path.rename(path.with_name(path.name+'.invalid-'+uuid.uuid4().hex))
            if attempt:
                raise
            path, record = cache.fetch(hour)
            if path is None:
                raise ValueError('Refetch of invalid CMORPH cache failed: '+record['error'])


def finalize_rows(paired, daily):
    rows, bad_pairs = [], set()
    for old in paired:
        row = old.copy()
        days = date_window(row['rainfall_date_start'], row['rainfall_date_end'])
        series = daily.get(row['record_id'], {})
        valid_days = sum(math.isfinite(series.get(d.isoformat(), float('nan'))) for d in days)
        value = window_mean(series, row['rainfall_date_start'], row['rainfall_date_end'])
        row.update(rain_24h_mm=value, rainfall_days_expected=len(days),
                   rainfall_days_complete=valid_days, rainfall_time_coverage=valid_days/len(days),
                   rainfall_aggregation='single_day_total' if len(days) == 1 else 'mean_daily_total_over_event_window',
                   rainfall_source='CMORPH_V1.0_ADJ_8km-30min',
                   rainfall_status='ok' if math.isfinite(value) else 'incomplete_rainfall')
        if not math.isfinite(value):
            bad_pairs.add(row['rainfall_pair_id'])
        rows.append(row)
    kept, excluded = [], []
    for row in rows:
        if row['rainfall_pair_id'] in bad_pairs:
            if row['rainfall_status'] == 'ok':
                row['rainfall_status'] = 'paired_row_missing_rainfall'
            excluded.append(row)
        else:
            kept.append(row)
    return kept, excluded


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def write_csv(path, rows, fields=None):
    fields = fields or list(dict.fromkeys(k for row in rows for k in row))
    with Path(path).open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: '' if isinstance(v, (float, np.floating)) and not math.isfinite(v) else v
                             for k, v in row.items()})


class SourceCache:
    """Fetch official hourly files; retain only decoded native-grid subsets."""
    def __init__(self, cache_dir, bounds):
        self.params = dict(var='cmorph', north=bounds[3], south=bounds[1],
                           east=bounds[2], west=bounds[0], transport='osdf_full_file_native_subset',
                           subset_rule='native_cells_intersecting_bounds')
        fingerprint = hashlib.sha256(json.dumps(self.params, sort_keys=True).encode()).hexdigest()[:12]
        self.directory = Path(cache_dir) / ('subset_'+fingerprint)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.thread_local = threading.local()
        write_json(self.directory/'request.json', dict(source=SOURCE, parameters=self.params))

    def fetch(self, hour):
        filename = f'CMORPH_V1.0_ADJ_8km-30min_{hour:%Y%m%d%H}.nc'
        raw_path = self.directory / filename
        subset_path = raw_path.with_suffix('.npz')
        url = f'{SOURCE}/{hour:%Y/%m}/{filename}'
        record = dict(utc_hour=hour.isoformat(), filename=str(subset_path.resolve()), url=url,
                      status='', sha256='', bytes=0, source_sha256='', source_bytes=0, resolved_url='', error='')
        if subset_path.exists():
            try:
                with np.load(subset_path, allow_pickle=False) as subset:
                    record.update(source_sha256=str(subset['source_sha256']), source_bytes=int(subset['source_bytes']),
                                  resolved_url=str(subset['resolved_url']))
                record.update(status='cached', sha256=file_hash(subset_path), bytes=subset_path.stat().st_size)
                return subset_path, record
            except (OSError, ValueError, KeyError, EOFError, zipfile.BadZipFile):
                subset_path.rename(subset_path.with_name(subset_path.name+'.invalid-'+uuid.uuid4().hex))
        if raw_path.exists():
            record.update(status='cached_raw', source_sha256=file_hash(raw_path), source_bytes=raw_path.stat().st_size)
            return raw_path, record
        if not hasattr(self.thread_local, 'session'):
            self.thread_local.session = requests.Session()
        for attempt in range(3):
            try:
                prefix = getattr(self.thread_local, 'mirror', SOURCE)
                download_url = f'{prefix}/{hour:%Y/%m}/{filename}'
                response = self.thread_local.session.get(download_url, timeout=(15, 30))
                if response.status_code == 404 and prefix != SOURCE:
                    response = self.thread_local.session.get(url, timeout=(15, 30))
                if response.status_code in {401, 403}:
                    raise PermissionError(f'CMORPH server requires authorization: HTTP {response.status_code}')
                response.raise_for_status()
                content = response.content
                if not content.startswith((b'CDF', b'\x89HDF')):
                    raise ValueError('Server returned a non-NetCDF response.')
                temp = raw_path.with_suffix('.nc.tmp')
                temp.write_bytes(content)
                temp.replace(raw_path)
                self.thread_local.mirror = response.url.rsplit('/', 3)[0]
                record.update(status='downloaded', source_sha256=file_hash(raw_path), source_bytes=len(content), resolved_url=response.url)
                return raw_path, record
            except PermissionError:
                raise
            except (requests.RequestException, ValueError) as exc:
                record['error'] = str(exc)[:500]
                if isinstance(exc, requests.HTTPError) and exc.response.status_code in {400, 404, 410}:
                    break
                if attempt < 2:
                    time.sleep(2**attempt)
        record['status'] = 'unavailable'
        return None, record


def augment(args):
    source = args.input.resolve()
    output = args.output.resolve()
    if output.exists():
        raise ValueError('Output already exists; choose a new version instead of overwriting it.')
    source_dataset = source/'dataset.csv'
    manifest = json.loads((source/'manifest.json').read_text(encoding='utf-8-sig'))
    if manifest['schema'] != 'regional-fixed-radius-v2' or file_hash(source_dataset) != manifest['dataset_sha256']:
        raise ValueError('Reviewed source schema/checksum mismatch.')
    with source_dataset.open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream))
    base_hashes = {p.name: file_hash(p) for p in source.iterdir() if p.is_file()}
    if not 1 <= args.workers <= 8:
        raise ValueError('--workers must be between 1 and 8.')
    for row in rows:
        if not all(math.isfinite(float(row[k])) for k in manifest['input_features']):
            raise ValueError('Source GIS features must be complete.')
        if float(row['analysis_radius_m']) != float(manifest['analysis_radius_m']):
            raise ValueError('Mixed spatial radii in source dataset.')
    excluded_ids = set(manifest.get('rainfall_date_policy', {}).get('excluded_record_ids', ['supp-db-013']))
    paired, exclusions = pair_rows(rows, excluded_ids, manifest['seed'])
    if not paired:
        raise ValueError('No eligible event date windows.')
    needed = {r['record_id']: date_window(r['rainfall_date_start'], r['rainfall_date_end']) for r in paired}
    all_days = sorted({d for dates in needed.values() for d in dates})
    hours = sorted({h for d in all_days for h in local_day_hours(d)})
    # One native-grid margin beyond every circle, including randomly located controls.
    bounds = [round(min(float(r['longitude']) for r in paired)-.15, 4),
              round(min(float(r['latitude']) for r in paired)-.15, 4),
              round(max(float(r['longitude']) for r in paired)+.15, 4),
              round(max(float(r['latitude']) for r in paired)+.15, 4)]
    cache = SourceCache(args.cache, bounds)
    print(f'CMORPH: {len(paired)//2} pairs; {len(all_days)} local days; {len(hours)} source hours; bounds={bounds}', flush=True)
    write_json(cache.directory/'job.json', dict(input_sha256=manifest['dataset_sha256'],
        local_days=[d.isoformat() for d in all_days], source_hours=len(hours), region_count=len(paired)))
    records, steps, weights, grid = [], {}, None, None
    last_progress = time.monotonic()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(cache.fetch, h): h for h in hours}
        for done, future in enumerate(as_completed(futures), 1):
            hour = futures[future]
            path, record = future.result()
            if path is not None:
                try:
                    path, record, times, values, transform = decode_hour(cache, hour, path, record, bounds)
                    if path.suffix == '.nc':
                        subset_path = path.with_suffix('.npz')
                        temp = subset_path.with_suffix('.npz.tmp')
                        with temp.open('wb') as stream:
                            np.savez_compressed(stream, times=[t.timestamp() for t in times], values=values,
                                transform=transform, source_sha256=record.get('source_sha256', file_hash(path)),
                                source_bytes=record.get('source_bytes', path.stat().st_size), resolved_url=record.get('resolved_url', ''))
                        temp.replace(subset_path)
                        record.update(filename=str(subset_path.resolve()), sha256=file_hash(subset_path), bytes=subset_path.stat().st_size)
                        path.unlink()  # Only this command's downloaded transient; the subset and source hash remain.
                    signature = (values.shape[1:], transform)
                    if grid is None:
                        grid = signature
                        weights = [circle_weights(float(r['longitude']), float(r['latitude']),
                            float(r['analysis_radius_m']), transform, values.shape[1:]) for r in paired]
                    if values.shape[1:] != grid[0] or not np.allclose(transform, grid[1], atol=1e-9, rtol=0):
                        raise ValueError('Inconsistent native CMORPH subset grid.')
                    vectors = np.empty((2, len(paired)))
                    for i, cells in enumerate(weights):
                        rr, cc, ww = zip(*cells)
                        vectors[:, i] = weighted_rates(values[:, rr, cc], ww)
                    for timestamp, vector in zip(times, vectors):
                        if timestamp in steps:
                            raise ValueError('duplicate CMORPH sample across files')
                        steps[timestamp] = vector
                except (ValueError, RuntimeError) as exc:
                    record.update(status='invalid_source', error=str(exc)[:500])
            records.append(record)
            if done % 100 == 0 or time.monotonic()-last_progress > 30 or done == len(hours):
                counts = {s: sum(r['status'] == s for r in records) for s in sorted({r['status'] for r in records})}
                print(f'CMORPH {done}/{len(hours)} hours: {counts}', flush=True)
                last_progress = time.monotonic()
    timestamps = sorted(steps)
    rates = np.array([steps[t] for t in timestamps]) if timestamps else np.empty((0, len(paired)))
    daily, daily_rows = {r['record_id']: {} for r in paired}, []
    for day in all_days:
        totals, coverage = daily_total(timestamps, rates, day)
        for i, row in enumerate(paired):
            rid = row['record_id']
            if day not in needed[rid]:
                continue
            daily[rid][day.isoformat()] = float(totals[i])
            daily_rows.append(dict(record_id=rid, local_date=day.isoformat(), rain_day_mm=float(totals[i]),
                halfhour_coverage=float(coverage[i]), expected_halfhours=48,
                complete_halfhours=int(round(coverage[i]*48))))
    kept, missing = finalize_rows(paired, daily)
    exclusions.extend(missing)
    # No source row or input artifact may change while a long network job runs.
    if base_hashes != {p.name: file_hash(p) for p in source.iterdir() if p.is_file()}:
        raise ValueError('Reviewed source files changed during rainfall extraction; no frozen output written.')
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = output.with_name(output.name+'.tmp')
    staging.mkdir()
    write_csv(staging/'dataset.csv', kept, list(kept[0]) if kept else list(paired[0])+[
        RAIN_FEATURE, 'rainfall_status'])
    write_csv(staging/'paired_candidates.csv', paired)
    write_csv(staging/'excluded_rows.csv', exclusions)
    write_csv(staging/'cmorph_daily_regions.csv', daily_rows)
    write_csv(staging/'source_files.csv', sorted(records, key=lambda r: r['utc_hour']))
    counts = [dict(split=s, label=l, n=sum(r['split'] == s and r['label'] == l for r in kept))
              for s in ['train', 'valid', 'test'] for l in ['0', '1']]
    report = dict(source_rows=len(rows), temporal_candidate_pairs=len(paired)//2,
        retained_rows=len(kept), retained_pairs=len(kept)//2,
        excluded_statuses={s: sum(r['rainfall_status'] == s for r in exclusions)
                           for s in sorted({r['rainfall_status'] for r in exclusions})},
        source_file_statuses={s: sum(r['status'] == s for r in records) for s in sorted({r['status'] for r in records})},
        counts=counts, training_run=False,
        trainable_splits_present=all(any(r['split'] == s and r['label'] == l for r in kept)
                                    for s in ['train', 'valid', 'test'] for l in ['0', '1']))
    result = dict(schema=SCHEMA, seed=manifest['seed'], analysis_radius_m=manifest['analysis_radius_m'],
        input_features=manifest['input_features']+[RAIN_FEATURE], gis=manifest['gis'],
        source_dataset_path=str(source_dataset), source_dataset_sha256=manifest['dataset_sha256'],
        reviewed_source_files_sha256=base_hashes, source='https://gdex.ucar.edu/datasets/d502002/',
        doi='10.5065/0EFN-KZ90', source_product='CMORPH_V1.0_ADJ_8km-30min',
        subset_parameters=cache.params, native_grid=dict(shape=grid[0], transform=grid[1]) if grid else None,
        spatial_method='Native CMORPH cell intersections with UTM48 circle; normalized intersection-area weights; no spatial interpolation.',
        temporal_method='CF 30-minute rates integrated to local UTC+7 calendar-day totals; inclusive arithmetic mean over event window; complete coverage required.',
        controls='One-to-one spatial pseudo-absences assigned positive rainfall windows within original split; original control event_date columns preserved; neither pair member crosses splits.',
        report_date_assumption_positive_ids=[r['record_id'] for r in kept if r['label'] == '1' and r.get('date_review_status') == 'user_reviewed_report_date_assumption'],
        dataset_sha256=file_hash(staging/'dataset.csv'),
        artifact_sha256={p.name: file_hash(p) for p in staging.iterdir() if p.is_file()},
        parent_spatial_manifest=manifest, summary=report,
        limits=['Pseudo-absences are not verified non-events.', 'CMORPH observed rainfall is not an archived weather forecast.',
                'Monthly date windows are coarse temporal labels.', 'Predicting with the 48-feature model requires supplied target-window rainfall; this augmentation does not train models.'])
    write_json(staging/'manifest.json', result)
    write_json(staging/'rainfall_report.json', report)
    (staging/'README.md').write_text(
        '# CMORPH rainfall augmentation\n\n'+f'{len(kept)} rows / {len(kept)//2} complete positive-control pairs.\n\n'
        'dataset.csv has the original GIS fields plus rain_24h_mm and rainfall quality metadata. '
        'Missing pairs and the recurring event remain in excluded_rows.csv. '
        'Rainfall windows are separate from original event dates, especially for controls. '
        'cmorph_daily_regions.csv and source_files.csv permit auditing. '
        'Read rainfall_report.json for availability and per-split counts. '
        'No model training was run. Use region_experiment.py train for this 48-feature schema; '
        'predict requires a supplied rain_24h_mm column.\n', encoding='utf-8')
    staging.rename(output)
    args.daily.parent.mkdir(parents=True, exist_ok=True)
    if args.daily.exists():
        if args.daily.read_bytes() != (output/'cmorph_daily_regions.csv').read_bytes():
            raise ValueError('Daily interim already exists with different content; frozen output is complete.')
    else:
        args.daily.write_bytes((output/'cmorph_daily_regions.csv').read_bytes())
    print(json.dumps(report, ensure_ascii=True), flush=True)
    print(f'Output: {output}', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=ROOT/'data/processed/r3500_dates_reviewed_v1')
    parser.add_argument('--output', type=Path, default=ROOT/'data/processed/r3500_cmorph_v1')
    parser.add_argument('--cache', type=Path, default=ROOT/'data/raw/rainfall/cmorph')
    parser.add_argument('--daily', type=Path, default=ROOT/'data/interim/cmorph_daily_regions.csv')
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    augment(args)


if __name__ == '__main__':
    main()
