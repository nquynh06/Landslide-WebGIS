r"""Clean regional inventory without changing source coordinates or event evidence.

Run from research/: .\run.ps1 is for the model CLI; use QGIS Python here:
& 'C:\Program Files\QGIS 4.2.3\bin\python-qgis.bat' clean_inventory_5km.py
"""
import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / '.deps')]

import numpy as np
import pandas as pd

from landslide_research.gis import GIS
from landslide_research.schema import FEATURES


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_csv(path, fields, rows):
    with path.open('x', encoding='utf-8-sig', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)


def main():
    source = ROOT / 'data/interim/inventory_coordinate_template.csv'
    output = ROOT / 'data/interim/inventory_5km_cleaned.csv'
    report = ROOT / 'reports/inventory_cleanup_5km_20261202'
    if output.exists() or report.exists():
        raise FileExistsError('Cleanup outputs already exist; choose new versioned paths.')
    source_bytes = source.read_bytes()
    source_hash = digest(source)
    with source.open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames
        rows = list(reader)
    assert rows and fields and len({r['record_id'] for r in rows}) == len(rows)
    assert all(None not in r and all(v is not None for v in r.values()) for r in rows)
    source_by_id = {r['record_id']: r for r in rows}

    print(f'Checking {len(rows)} source records against GIS...', flush=True)
    gis = GIS(ROOT.parent.parent / 'QGIS/ie402')
    extracted = gis.extract(pd.DataFrame(rows)).to_dict('records')
    metadata = {}
    candidates = defaultdict(list)
    for index, (original, sampled) in enumerate(zip(rows, extracted)):
        radius = float(original['uncertainty_m'])
        reason = ''
        if not math.isfinite(radius) or not 0 < radius <= 5000:
            reason = 'outside_accepted_uncertainty_range'
        elif sampled['gis_status'] != 'ok':
            reason = sampled['gis_status']
        missing = [key for key in FEATURES if not np.isfinite(sampled[key])]
        metadata[original['record_id']] = {
            'sampling_cell_id': sampled['cell_id'],
            'gis_status': sampled['gis_status'],
            'missing_features': json.dumps(missing),
            'cleaning_status': reason,
            'representative_record_id': '',
            **{key: sampled[key] if np.isfinite(sampled[key]) else '' for key in FEATURES},
        }
        if not reason:
            candidates[sampled['cell_id']].append((radius, index, original))

    retained_ids = set()
    duplicate_links = []
    for cell_id, members in candidates.items():
        # One representative per sampling cell; the full events remain in the audit.
        members.sort(key=lambda entry: (entry[0], entry[1]))
        representative = members[0][2]['record_id']
        retained_ids.add(representative)
        for rank, (_, _, original) in enumerate(members):
            record_id = original['record_id']
            metadata[record_id]['cleaning_status'] = 'retained' if rank == 0 else 'duplicate_sampling_cell'
            metadata[record_id]['representative_record_id'] = representative
            if len(members) > 1:
                duplicate_links.append({
                    'record_id': record_id,
                    'representative_record_id': representative,
                    'sampling_cell_id': cell_id,
                    'uncertainty_m': original['uncertainty_m'],
                    'is_representative': rank == 0,
                    'reported_time': original['reported_time'],
                    'location_text': original['location_text'],
                })

    clean_fields = fields + ['analysis_radius_m', 'regional_location_accepted', 'sampling_cell_id']
    cleaned = [{**r, 'analysis_radius_m': '5000', 'regional_location_accepted': 'True',
                'sampling_cell_id': metadata[r['record_id']]['sampling_cell_id']}
               for r in rows if r['record_id'] in retained_ids]
    audit = [{**r, **metadata[r['record_id']]} for r in rows]
    audit_fields = fields + list(next(iter(metadata.values())))
    excluded = [r for r in audit if r['cleaning_status'] != 'retained']
    assert len(cleaned) + len(excluded) == len(rows)
    assert len({r['sampling_cell_id'] for r in cleaned}) == len(cleaned)
    assert len({(float(r['longitude']), float(r['latitude'])) for r in cleaned}) == len(cleaned)
    assert all(metadata[r['record_id']]['gis_status'] == 'ok' for r in cleaned)
    assert all(all(r[k] == source_by_id[r['record_id']][k] for k in fields) for r in cleaned)
    assert all(link['representative_record_id'] in retained_ids for link in duplicate_links)
    assert digest(source) == source_hash

    report.mkdir(parents=True)
    (report / 'source_inventory.csv').write_bytes(source_bytes)
    write_csv(output, clean_fields, cleaned)
    write_csv(report / 'excluded_rows.csv', audit_fields, excluded)
    write_csv(report / 'gis_audit.csv', audit_fields, audit)
    write_csv(report / 'duplicate_cell_members.csv', list(duplicate_links[0]) if duplicate_links else [
        'record_id', 'representative_record_id', 'sampling_cell_id', 'uncertainty_m',
        'is_representative', 'reported_time', 'location_text'], duplicate_links)
    with output.open(encoding='utf-8-sig', newline='') as handle:
        assert list(csv.DictReader(handle)) == cleaned
    counts = dict(Counter(r['cleaning_status'] for r in audit))
    verification = {
        'status': 'passed',
        'analysis_radius_m': 5000,
        'source_rows': len(rows), 'retained_rows': len(cleaned), 'excluded_rows': len(excluded),
        'cleaning_counts': counts,
        'duplicate_cell_groups': sum(len(group) > 1 for group in candidates.values()),
        'source_sha256': source_hash, 'source_unchanged': digest(source) == source_hash,
        'output_sha256': digest(output), 'source_columns_preserved': fields,
        'representative_rule': 'Complete GIS and accepted uncertainty first; minimum uncertainty_m; source order breaks ties.',
        'duplicate_meaning': 'Same 250 m sampling cell; not a declaration of duplicate events.',
        'regional_location_accepted_meaning': 'Passes the user-approved <=5 km working-radius filter and spatial/GIS cleaning; not independently verified positional accuracy.',
        'unchanged': ['coordinates', 'source evidence', 'point-model eligibility', 'process/site/event review fields'],
        'water_landcover_retained': [r['record_id'] for r in audit if r['cleaning_status'] == 'retained' and r['landcover'] == 80],
        'gis': gis.fingerprint(),
        'checks': ['input IDs and CSV structure', 'all retained rows inside AOI with complete GIS',
                   'unique coordinates and 250 m cells', 'source values preserved',
                   'input/retained/excluded reconciliation', 'all representatives retained',
                   'CSV export round trip', 'original input checksum unchanged'],
    }
    (report / 'verification.json').write_text(json.dumps(verification, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({key: verification[key] for key in [
        'status', 'source_rows', 'retained_rows', 'excluded_rows', 'cleaning_counts',
        'duplicate_cell_groups', 'source_unchanged', 'water_landcover_retained']}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
