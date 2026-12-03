"""Inventory, label-independent spatial partition, and pseudo-absence sampling."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

SPLITS = ['train', 'valid', 'test']
GROUPS = ['block_id', 'cell_id', 'site_id', 'event_id']


def prepare_inventory(path):
    raw = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    rows = []
    for i, source in enumerate(raw, 1):
        rows.append(dict(record_id=f'inventory-{i:04d}', source_stt=source.get('stt'),
                         province=source.get('tinh', ''), reported_time=source.get('thoi_gian', ''),
                         location_text=source.get('dia_diem', ''), description=source.get('dien_bien', ''),
                         sources=json.dumps(source.get('nguon', []), ensure_ascii=False),
                         longitude=np.nan, latitude=np.nan, location_quality='unresolved',
                         uncertainty_m=np.nan, site_id='', event_id='', process_type='',
                         location_role='', eligible_for_primary_model=False,
                         label=1, label_source='reported_inventory_unverified',
                         review_notes=''))
    return pd.DataFrame(rows)


def check_splits(frame, require_all=True):
    required = ['record_id', 'cell_id', 'block_id', 'split']
    missing = set(required) - set(frame)
    if missing:
        raise ValueError(f'Missing split metadata: {sorted(missing)}')
    for column in required:
        if frame[column].isna().any() or frame[column].astype(str).str.strip().eq('').any():
            raise ValueError(f'Missing split metadata: {column}')
    if not frame.record_id.is_unique or not frame.cell_id.is_unique:
        raise ValueError('duplicate record/cell: deduplicate observations to one sample per cell first.')
    if not set(frame.split).issubset(SPLITS) or (require_all and set(frame.split) != set(SPLITS)):
        raise ValueError('Expected train, valid, test splits.')
    for column in GROUPS:
        if column in frame:
            values = frame[column].fillna('').astype(str).str.strip()
            counts = frame.assign(_group=values).loc[values.ne('')].groupby('_group')['split'].nunique()
            if (counts > 1).any():
                raise ValueError(f'Spatial/group leakage in {column}: {counts[counts > 1].index[0]}')


def partition(frame, all_blocks, seed=42, block_size=20000, fractions=(.6, .2, .2)):
    """Join blocks linked by an event/site/cell, then allocate entire components.

    Class labels never influence allocation. Insufficient groups fail explicitly.
    Remaining empty AOI blocks are allocated before drawing any controls.
    """
    if len(fractions) != 3 or min(fractions) <= 0 or not np.isclose(sum(fractions), 1):
        raise ValueError('Three positive split fractions must sum to one.')
    if not np.isfinite(block_size) or block_size <= 0:
        raise ValueError('block_size must be positive.')
    frame = frame.copy().reset_index(drop=True)
    for col in ['record_id', 'cell_id', 'block_id']:
        if col not in frame or frame[col].isna().any() or frame[col].astype(str).str.strip().eq('').any():
            raise ValueError(f'Missing {col}; extract valid GIS coordinates first.')
    if not frame.record_id.is_unique or not frame.cell_id.is_unique:
        raise ValueError('duplicate record/cell: resolve repeated observations before splitting.')
    blocks = sorted(set(all_blocks))
    if not set(frame.block_id).issubset(blocks):
        raise ValueError('Point block absent from AOI block map; check block_size/grid.')
    parent = {block: block for block in blocks}

    def root(block):
        while parent[block] != block:
            parent[block] = parent[parent[block]]
            block = parent[block]
        return block

    for column in ['site_id', 'event_id', 'cell_id']:
        if column in frame:
            keys = frame[column].fillna('').astype(str).str.strip()
            for _, group in frame.loc[keys.ne('')].groupby(keys[keys.ne('')]):
                head = group.block_id.iloc[0]
                for block in group.block_id:
                    parent[root(block)] = root(head)
    occupied = sorted({root(b) for b in frame.block_id})
    if len(occupied) < 3:
        raise ValueError('Need at least three independent spatial/event groups; no random-row fallback.')
    rng = np.random.default_rng(seed)
    shuffled = rng.permutation(occupied).tolist()
    # Allocate by independent group counts; report actual sample fractions separately.
    n = len(shuffled)
    n_test = max(1, round(n * fractions[2]))
    n_valid = max(1, round(n * fractions[1]))
    if n_test + n_valid >= n:
        n_test = n_valid = 1
    assignment = {b: ('test' if i < n_test else 'valid' if i < n_test + n_valid else 'train')
                  for i, b in enumerate(shuffled)}
    for block in blocks:
        key = root(block)
        if key not in assignment:
            assignment[key] = str(rng.choice(SPLITS, p=fractions))
    mapping = {b: assignment[root(b)] for b in blocks}
    frame['split'] = frame.block_id.map(mapping)
    check_splits(frame)
    manifest = dict(seed=seed, block_size=block_size, fractions=list(fractions), blocks=mapping,
                    strategy='spatial blocks linked by site/event/cell; labels not used',
                    sample_counts=frame.split.value_counts().to_dict())
    return frame, manifest


def sample_controls(gis, positives, regions, ratio=1, buffer_m=500, seed=42):
    """Uniform eligible cells within each frozen split, without terrain score filters."""
    check_splits(positives)
    if not positives.label.eq(1).all():
        raise ValueError('sample-controls expects positives only.')
    if not np.isfinite([ratio, buffer_m]).all() or ratio <= 0 or buffer_m < 0:
        raise ValueError('ratio must be positive; buffer_m must be nonnegative.')
    uncertainty = pd.to_numeric(positives.get('uncertainty_m'), errors='coerce')
    if uncertainty is None or not np.isfinite(uncertainty).all() or (uncertainty < 0).any():
        raise ValueError('Every positive needs a reviewed nonnegative uncertainty_m.')
    if 'location_quality' not in positives or not positives.location_quality.eq('point_supported').all():
        raise ValueError('Use reviewed point_supported positives; retain approximate/unresolved separately.')
    block_size = regions['block_size']
    if any(regions['blocks'].get(row.block_id) != row.split for row in positives.itertuples()):
        raise ValueError('Positive split disagrees with frozen region map.')
    rr, cc = np.where(gis.valid)
    xx, yy = gis.cell_xy(rr, cc)
    eligible = np.ones(len(rr), dtype=bool)
    for (_, p), uncertainty_m in zip(positives.iterrows(), uncertainty):
        eligible &= np.hypot(xx - p.x, yy - p.y) >= buffer_m + uncertainty_m
    cells = np.array([f'{r}:{c}' for r, c in zip(rr, cc)])
    eligible &= ~np.isin(cells, positives.cell_id)
    block_ids = np.array([gis.block_id(x, y, block_size) for x, y in zip(xx, yy)])
    allocation = np.array([regions['blocks'].get(b, '') for b in block_ids])
    rng = np.random.default_rng(seed)
    rows = []
    for split in SPLITS:
        count = int(np.ceil(positives.split.eq(split).sum() * ratio))
        indices = np.flatnonzero(eligible & (allocation == split))
        if len(indices) < count:
            raise ValueError(f'Insufficient eligible control cells in {split}: need {count}, have {len(indices)}.')
        for index in rng.choice(indices, size=count, replace=False):
            lon, lat, _ = gis.to_wgs.TransformPoint(float(xx[index]), float(yy[index]))
            rows.append(dict(record_id=f'control-{cells[index]}', longitude=lon, latitude=lat,
                             label=0, label_source='pseudo_absence_uniform_cell', split=split,
                             location_quality='synthetic_control', uncertainty_m=0))
    controls = gis.extract(pd.DataFrame(rows), block_size=block_size)
    combined = pd.concat([positives, controls], ignore_index=True)
    check_splits(combined)
    return combined


def frame_hash(frame):
    # Stable byte-level representation of the rows actually used in fitting/selection.
    return hashlib.sha256(frame.to_csv(index=False, lineterminator='\n').encode('utf-8')).hexdigest()


def file_hash(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def split_summary(frame):
    from scipy.spatial import cKDTree
    result = dict(counts=frame.groupby(['split', 'label']).size().rename('n').reset_index().to_dict('records'),
                  blocks=frame.groupby('split').block_id.nunique().to_dict(), nearest_cross_split_m={})
    if {'x', 'y'}.issubset(frame) and np.isfinite(frame[['x', 'y']]).all().all():
        for i, first in enumerate(SPLITS):
            for second in SPLITS[i + 1:]:
                a = frame.loc[frame.split == first, ['x', 'y']].to_numpy()
                b = frame.loc[frame.split == second, ['x', 'y']].to_numpy()
                result['nearest_cross_split_m'][f'{first}-{second}'] = float(cKDTree(a).query(b)[0].min())
    if 'gis_province' in frame:
        result['province_counts'] = frame.groupby(['split', 'gis_province', 'label']).size().rename('n').reset_index().to_dict('records')
    return result
