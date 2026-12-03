"""Rainfall arithmetic, temporal alignment and pseudo-absence pairing."""
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pytest

import cmorph_rainfall as rain


def test_vietnam_day_uses_previous_utc_evening():
    hours = rain.local_day_hours(date(2020, 1, 2))
    assert len(hours) == 24
    assert hours[0] == datetime(2020, 1, 1, 17, tzinfo=timezone.utc)
    assert hours[-1] == datetime(2020, 1, 2, 16, tzinfo=timezone.utc)


def test_area_weighted_rain_preserves_native_cell_contribution_and_missingness():
    values = np.array([[4., 12.], [8., 4.], [4., np.nan]])
    got = rain.weighted_rates(values, np.array([.25, .75]))
    np.testing.assert_allclose(got[:2], [10., 5.])
    assert np.isnan(got[2])


def test_day_integrates_rates_and_rejects_gaps_or_duplicate_times():
    start = datetime(2020, 1, 1, 17, tzinfo=timezone.utc)
    times = [start + timedelta(minutes=30*i) for i in range(48)]
    rates = np.full((48, 2), 2.)
    rates[10, 1] = np.nan
    got, coverage = rain.daily_total(times, rates, date(2020, 1, 2))
    assert got[0] == pytest.approx(48.)
    assert np.isnan(got[1])
    np.testing.assert_allclose(coverage, [1., 47/48])
    got, coverage = rain.daily_total(times[:-1], rates[:-1], date(2020, 1, 2))
    assert np.isnan(got).all()
    with pytest.raises(ValueError, match='duplicate'):
        rain.daily_total(times + [times[0]], np.vstack([rates, rates[:1]]), date(2020, 1, 2))


def test_date_window_averages_daily_totals_without_zero_filling():
    days = {'2018-08-03': 40., '2018-08-04': 60.}
    assert rain.window_mean(days, '2018-08-03', '2018-08-04') == 50.
    assert rain.window_mean(days, '2018-08-03', '2018-08-03') == 40.
    assert np.isnan(rain.window_mean(days, '2018-08-03', '2018-08-05'))
    with pytest.raises(ValueError, match='reversed'):
        rain.window_mean(days, '2018-08-04', '2018-08-03')


def test_control_dates_are_paired_inside_split_without_editing_source():
    rows = [
        dict(record_id='p1', label='1', split='train', event_date_start='2018-01-10', event_date_end='2018-01-10', event_date_status='ok', date_review_status='user_reviewed'),
        dict(record_id='p2', label='1', split='valid', event_date_start='2018-06-01', event_date_end='2018-07-31', event_date_status='needs_review', date_review_status='source_checked_month_only'),
        dict(record_id='supp-db-013', label='1', split='train', event_date_start='', event_date_end='', event_date_status='multiple_dates'),
        dict(record_id='c2', label='0', split='valid', event_date_start='', event_date_end=''),
        dict(record_id='c1', label='0', split='train', event_date_start='', event_date_end=''),
        dict(record_id='c3', label='0', split='train', event_date_start='', event_date_end=''),
    ]
    result, excluded = rain.pair_rows(rows, {'supp-db-013'}, 42)
    assert len(result) == 4
    index = {r['record_id']: r for r in result}
    assert index['c2']['rainfall_date_start'] == '2018-06-01'
    assert index['c2']['rainfall_date_end'] == '2018-07-31'
    assert index['c2']['rainfall_pair_id'] == 'p2'
    assert index['c2']['event_date_start'] == ''
    assert all(r['rainfall_pair_id'] == 'p1' for r in result if r['split'] == 'train')
    assert len(excluded) == 2
    assert all('rainfall_pair_id' not in r for r in rows)
    assert rain.pair_rows(rows, {'supp-db-013'}, 42) == (result, excluded)


def test_cell_intersections_cover_circle_and_sum_to_one():
    weights = rain.circle_weights(103.5, 21.5, 3500, (103., .1, 0., 22., 0., -.1), (10, 10))
    assert len(weights) > 1
    assert sum(w for _, _, w in weights) == pytest.approx(1.)
    assert all(w > 0 for _, _, w in weights)


def test_missing_control_rain_excludes_whole_pair_but_retains_audit():
    paired = [dict(record_id='p', label='1', rainfall_pair_id='p', rainfall_date_start='2018-08-03', rainfall_date_end='2018-08-04'),
              dict(record_id='c', label='0', rainfall_pair_id='p', rainfall_date_start='2018-08-03', rainfall_date_end='2018-08-04')]
    kept, excluded = rain.finalize_rows(paired, {'p': {'2018-08-03': 40., '2018-08-04': 60.},
                                               'c': {'2018-08-03': 10.}})
    assert kept == []
    assert len(excluded) == 2
    assert excluded[0]['rain_24h_mm'] == 50.
    assert excluded[0]['rainfall_status'] == 'paired_row_missing_rainfall'
    assert excluded[1]['rainfall_status'] == 'incomplete_rainfall'
    kept, excluded = rain.finalize_rows(paired, {'p': {'2018-08-03': 40., '2018-08-04': 60.},
                                               'c': {'2018-08-03': 10., '2018-08-04': 20.}})
    assert len(kept) == 2 and not excluded
    assert [r['rain_24h_mm'] for r in kept] == [50., 15.]
    assert all(r['rainfall_days_expected'] == 2 for r in kept)


def test_hour_parser_applies_scale_and_keeps_decoded_subsets_equal(tmp_path):
    from scipy.io import netcdf_file
    path = tmp_path / 'tọa độ packed.nc'
    with netcdf_file(path, 'w') as nc:
        for dim, n in [('time', 2), ('lat', 2), ('lon', 2)]:
            nc.createDimension(dim, n)
        t = nc.createVariable('time', 'i', ('time',))
        t[:] = [1577836800, 1577838600]
        t.units = 'seconds since 1970-01-01 00:00:00 0:00'
        for dim, values in [('lat', [21., 22.]), ('lon', [103., 104.])]:
            v = nc.createVariable(dim, 'd', (dim,)); v[:] = values
            v.units = 'degrees_north' if dim == 'lat' else 'degrees_east'
        nc.time_coverage_resolution = 'PT30M'
        v = nc.createVariable('cmorph', 'h', ('time', 'lat', 'lon'))
        v.units = 'mm/hr'; v.scale_factor = np.float32(.01); v.missing_value = np.int16(-999)
        v[:] = [[[200, -999], [400, 600]], [[800, 1000], [1200, 1400]]]
    _, values, _ = rain.read_hour(path, datetime(2020, 1, 1, tzinfo=timezone.utc))
    assert np.nanmax(values) == pytest.approx(14.)
    assert np.isnan(values).sum() == 1
    with pytest.raises(ValueError, match='requested hour'):
        rain.read_hour(path, datetime(2020, 1, 2, tzinfo=timezone.utc))


def test_augmentation_exports_complete_pairs_and_preserves_reviewed_source(tmp_path, monkeypatch):
    from argparse import Namespace
    import csv
    import json
    from scipy.io import netcdf_file

    source = tmp_path / 'reviewed'; source.mkdir()
    rows = [dict(record_id='p', label='1', split='train', longitude='103.5', latitude='21.5',
                 analysis_radius_m='3500', slope_mean='12.5', event_date_start='2020-01-02',
                 event_date_end='2020-01-02', event_date_status='ok', date_review_status='user_reviewed'),
            dict(record_id='c', label='0', split='train', longitude='103.6', latitude='21.6',
                 analysis_radius_m='3500', slope_mean='8.5', event_date_start='',
                 event_date_end='', event_date_status='not_assigned_control', date_review_status='')]
    rain.write_csv(source/'dataset.csv', rows)
    rain.write_json(source/'manifest.json', dict(schema='regional-fixed-radius-v2', seed=42,
        dataset_sha256=rain.file_hash(source/'dataset.csv'), input_features=['slope_mean'],
        analysis_radius_m=3500, gis={}))
    original = {p.name: p.read_bytes() for p in source.iterdir()}

    def local_source(self, hour):
        path = self.directory / (hour.strftime('%Y%m%d%H')+'.nc')
        with netcdf_file(path, 'w') as nc:
            for dim in ['time', 'lat', 'lon']:
                nc.createDimension(dim, 2)
            t = nc.createVariable('time', 'i', ('time',))
            t[:] = [int(hour.timestamp()), int(hour.timestamp())+1800]
            t.units = 'seconds since 1970-01-01 00:00:00 0:00'
            for dim, coords in [('lat', [21., 22.]), ('lon', [103., 104.])]:
                v = nc.createVariable(dim, 'd', (dim,)); v[:] = coords
                v.units = 'degrees_north' if dim == 'lat' else 'degrees_east'
            nc.time_coverage_resolution = 'PT30M'
            v = nc.createVariable('cmorph', 'h', ('time', 'lat', 'lon'))
            v.units = 'mm/hr'; v.scale_factor = np.float32(.01)
            v[:] = np.full((2, 2, 2), 200)
        return path, dict(utc_hour=hour.isoformat(), status='cached', sha256=rain.file_hash(path))

    monkeypatch.setattr(rain.SourceCache, 'fetch', local_source)
    args = Namespace(input=source, output=tmp_path/'cmorph', cache=tmp_path/'cache',
                     daily=tmp_path/'daily.csv', workers=2)
    rain.augment(args)
    with (args.output/'dataset.csv').open(encoding='utf-8-sig', newline='') as stream:
        output = {r['record_id']: r for r in csv.DictReader(stream)}
    assert len(output) == 2
    for row in rows:
        assert all(output[row['record_id']][k] == v for k, v in row.items())
        assert float(output[row['record_id']]['rain_24h_mm']) == pytest.approx(48.)
    assert output['c']['rainfall_date_start'] == '2020-01-02'
    m = json.loads((args.output/'manifest.json').read_text(encoding='utf-8'))
    assert m['input_features'] == ['slope_mean', 'rain_24h_mm']
    assert m['dataset_sha256'] == rain.file_hash(args.output/'dataset.csv')
    assert {p.name: p.read_bytes() for p in source.iterdir()} == original
    assert args.daily.exists()
    with pytest.raises(ValueError, match='Output already exists'):
        rain.augment(args)


def test_native_subset_decodes_packing_and_flips_latitude_north_up(tmp_path):
    from scipy.io import netcdf_file
    path = tmp_path/'native.nc'
    with netcdf_file(path, 'w') as nc:
        nc.time_coverage_resolution = 'PT30M'
        for dim, n in [('time', 2), ('lat', 4), ('lon', 4)]:
            nc.createDimension(dim, n)
        for dim, coords in [('lat', [20., 21., 22., 23.]), ('lon', [102., 103., 104., 105.])]:
            v = nc.createVariable(dim, 'd', (dim,)); v[:] = coords
            v.units = 'degrees_north' if dim == 'lat' else 'degrees_east'
        t = nc.createVariable('time', 'i', ('time',)); t[:] = [1577836800, 1577838600]
        t.units = 'seconds since 1970-01-01 00:00:00 0:00'
        v = nc.createVariable('cmorph', 'h', ('time', 'lat', 'lon'))
        v[:] = np.tile(np.arange(16).reshape(1, 4, 4)*100, (2, 1, 1))
        v.units = 'mm/hr'; v.scale_factor = .01; v.missing_value = -999
    times, values, transform = rain.read_hour(path, bounds=[102.6, 20.6, 104.4, 22.4])
    assert values.shape == (2, 2, 2)
    np.testing.assert_allclose(values[0], [[9., 10.], [5., 6.]])
    assert transform == (102.5, 1., 0., 22.5, 0., -1.)
    assert times[0] == datetime(2020, 1, 1, tzinfo=timezone.utc)


def test_bad_cached_netcdf_is_quarantined_and_refetched_once(tmp_path):
    bad = tmp_path/'broken.nc'; bad.write_bytes(b'CDF\x01truncated')
    good = tmp_path/'good.npz'
    hour = datetime(2020, 1, 1, tzinfo=timezone.utc)
    np.savez_compressed(good, times=[hour.timestamp(), hour.timestamp()+1800],
                        values=np.ones((2, 2, 2)), transform=[103., .1, 0., 22., 0., -.1])

    class Cache:
        def fetch(self, requested):
            assert requested == hour
            return good, dict(status='downloaded')

    path, record, times, values, _ = rain.decode_hour(Cache(), hour, bad, dict(status='cached_raw'), None)
    assert path == good and record['status'] == 'downloaded'
    assert values.shape == (2, 2, 2) and len(times) == 2
    assert not bad.exists()
    assert len(list(tmp_path.glob('broken.nc.invalid-*'))) == 1


def test_corrupt_npz_does_not_abort_source_fetch(tmp_path, monkeypatch):
    from types import SimpleNamespace
    cache = rain.SourceCache(tmp_path, [102., 20., 105., 23.])
    hour = datetime(2020, 1, 1, tzinfo=timezone.utc)
    bad = cache.directory/'CMORPH_V1.0_ADJ_8km-30min_2020010100.npz'
    bad.write_bytes(b'not-a-zip')
    response = SimpleNamespace(status_code=200, content=b'CDF\x01replacement',
        url=rain.SOURCE+'/2020/01/CMORPH_V1.0_ADJ_8km-30min_2020010100.nc', raise_for_status=lambda: None)
    monkeypatch.setattr(rain.requests, 'Session', lambda: SimpleNamespace(get=lambda *a, **k: response))
    path, record = cache.fetch(hour)
    assert path.suffix == '.nc' and path.read_bytes() == response.content
    assert record['status'] == 'downloaded'
    assert not bad.exists()
    assert len(list(cache.directory.glob('*.npz.invalid-*'))) == 1
