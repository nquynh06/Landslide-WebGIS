"""Regional features and spatial checks; point-pipeline contracts stay separate."""
import math

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from osgeo import ogr

from .data import SPLITS
from .schema import NUMERIC, CATEGORIES

REGION_FEATURES = [f'{name}_{stat}' for name in NUMERIC for stat in ['mean', 'p90']]
REGION_FEATURES += [f'{name}_fraction_{code}' for name, codes in CATEGORIES.items() for code in codes]


def circle_cells(gis, x, y, radius):
    """Return in-grid cell centres within a metric circle, plus full-circle count."""
    if not np.isfinite([x, y, radius]).all() or not 500 <= radius <= 5000:
        raise ValueError('Regional radius must be finite and within 500–5000 m.')
    col = math.floor((x - gis.gt[0]) / gis.gt[1])
    row = math.floor((y - gis.gt[3]) / gis.gt[5])
    n = math.ceil(radius / min(gis.gt[1], -gis.gt[5])) + 1
    rr, cc = np.mgrid[row-n:row+n+1, col-n:col+n+1]
    xx, yy = gis.cell_xy(rr, cc)
    circle = (xx - x) ** 2 + (yy - y) ** 2 <= radius ** 2
    inside = circle & (rr >= 0) & (rr < gis.height) & (cc >= 0) & (cc < gis.width)
    return rr[inside], cc[inside], int(circle.sum())


def allocation_grid(gis, regions):
    result = np.full((gis.height, gis.width), -1, dtype=np.int8)
    xx, _ = gis.cell_xy(0, np.arange(gis.width))
    _, yy = gis.cell_xy(np.arange(gis.height), 0)
    bx = np.floor(xx / regions['block_size']).astype(int)
    by = np.floor(yy / regions['block_size']).astype(int)
    for block, split in regions['blocks'].items():
        x, y = map(int, block.split(':'))
        result[np.ix_(by == y, bx == x)] = SPLITS.index(split)
    return result


def extract_region(gis, source, coverage_min=.9, allocation=None):
    """Complete-case regional mask shared by all 47 statistics; no imputation."""
    out = {**source, **{f: np.nan for f in REGION_FEATURES}, 'region_status': 'invalid_coordinate'}
    lon, lat = float(source['longitude']), float(source['latitude'])
    radius = float(source['analysis_radius_m'])
    if not np.isfinite([lon, lat]).all() or not (-180 <= lon <= 180 and -90 <= lat <= 90):
        return out
    if not 0 < coverage_min <= 1:
        raise ValueError('coverage_min must be in (0, 1].')
    x, y, _ = gis.to_grid.TransformPoint(lon, lat)
    rr, cc, total = circle_cells(gis, x, y, radius)
    row = math.floor((y - gis.gt[3]) / gis.gt[5])
    col = math.floor((x - gis.gt[0]) / gis.gt[1])
    out.update(x=x, y=y, analysis_radius_m=radius, cell_id=f'{row}:{col}')
    if not (0 <= row < gis.height and 0 <= col < gis.width) or not gis.aoi[row, col]:
        out['region_status'] = 'outside_aoi'
        return out
    point = ogr.Geometry(ogr.wkbPoint)
    point.AddPoint_2D(x, y)
    if not any(p.Intersects(point) for p in gis.polygons):
        out['region_status'] = 'outside_aoi'
        return out
    in_aoi = gis.aoi[rr, cc]
    ar, ac = rr[in_aoi], cc[in_aoi]
    valid = gis.valid[ar, ac]
    vr, vc = ar[valid], ac[valid]
    out.update(aoi_cell_count=len(ar), valid_cell_count=len(vr),
               aoi_fraction=len(ar) / total if total else 0.,
               gis_coverage=len(vr) / len(ar) if len(ar) else 0.)
    if allocation is not None and not np.all(allocation[ar, ac] == SPLITS.index(source['split'])):
        out['region_status'] = 'crosses_split_boundary'
        return out
    if not len(vr) or out['gis_coverage'] < coverage_min:
        out['region_status'] = 'insufficient_coverage'
        return out
    for name in NUMERIC:
        values = gis.arrays[name][vr, vc]
        out[f'{name}_mean'] = float(values.mean())
        out[f'{name}_p90'] = float(np.percentile(values, 90, method='linear'))
    for name, codes in CATEGORIES.items():
        values = gis.arrays[name][vr, vc]
        for code in codes:
            out[f'{name}_fraction_{code}'] = float(np.mean(values == code))
    out['region_status'] = 'ok'
    return out


def controls(gis, positives, known, allocation, regions, coverage_min=.9, seed=42):
    """Freeze radii from train positives, then sample uniform eligible cell centres."""
    train_radii = positives.loc[positives.split == 'train', 'analysis_radius_m'].to_numpy(float)
    if not len(train_radii):
        raise ValueError('No train radii available for controls.')
    rr, cc = np.where(gis.valid)
    xx, yy = gis.cell_xy(rr, cc)
    xy = np.column_stack([xx, yy])
    clearance = np.full(len(rr), np.inf)
    uncertainty = pd.to_numeric(known.uncertainty_m, errors='raise')
    if not np.isfinite(uncertainty).all() or (uncertainty <= 0).any():
        raise ValueError('Every exclusion record needs a positive finite uncertainty.')
    for radius, group in known.groupby(uncertainty):
        xyz = np.array([gis.to_grid.TransformPoint(float(r.longitude), float(r.latitude))[:2]
                        for r in group.itertuples()])
        clearance = np.minimum(clearance, cKDTree(xyz).query(xy)[0] - radius)
    rng = np.random.default_rng(seed)
    out, attempted = [], {}
    used = set(positives.cell_id.astype(str))
    for split in SPLITS:
        count = int(positives.split.eq(split).sum())
        radii = rng.choice(train_radii, size=count, replace=True)
        pool = rng.permutation(np.flatnonzero(allocation[rr, cc] == SPLITS.index(split)))
        attempted[split] = 0
        for radius in radii:
            found = False
            for i in pool:
                cell_id = f'{rr[i]}:{cc[i]}'
                if cell_id in used or clearance[i] <= radius:
                    continue
                lon, lat, _ = gis.to_wgs.TransformPoint(float(xx[i]), float(yy[i]))
                candidate = dict(record_id=f'control-region-{cell_id}', longitude=lon, latitude=lat,
                                 analysis_radius_m=float(radius), uncertainty_m=np.nan,
                                 label=0, label_source='pseudo_absence_uniform_region', split=split,
                                 block_id=gis.block_id(xx[i], yy[i], regions['block_size']),
                                 nearest_known_clearance_m=float(clearance[i]))
                attempted[split] += 1
                row = extract_region(gis, candidate, coverage_min, allocation)
                if row['region_status'] == 'ok':
                    out.append(row)
                    used.add(cell_id)
                    found = True
                    break
            if not found:
                raise ValueError(f'Insufficient control regions in {split} for radius {radius}; no fallback.')
    return pd.DataFrame(out), attempted


def verify_footprints(gis, frame):
    """Independent audit: no sampled AOI cell is shared across different splits."""
    footprints = {}
    for split in SPLITS:
        mask = np.zeros_like(gis.aoi)
        for p in frame.loc[frame.split == split].itertuples():
            rr, cc, _ = circle_cells(gis, p.x, p.y, p.analysis_radius_m)
            in_aoi = gis.aoi[rr, cc]
            mask[rr[in_aoi], cc[in_aoi]] = True
        footprints[split] = mask
    counts = {}
    for i, a in enumerate(SPLITS):
        for b in SPLITS[i+1:]:
            counts[f'{a}-{b}'] = int(np.sum(footprints[a] & footprints[b]))
    if any(counts.values()):
        raise ValueError(f'Overlapping regional footprints across splits: {counts}')
    return counts
