"""Explicit stages: no command silently trains on unresolved inventory or test labels."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .data import prepare_inventory, partition, sample_controls, frame_hash, file_hash, split_summary
from .gis import GIS
from .model import train, evaluate, predict, load_bundle, write_json
from .schema import CATEGORIES, NUMERIC

ROOT = Path(__file__).resolve().parents[2]


def read_csv(path):
    # Keep IDs as strings, including identifiers such as 001.
    return pd.read_csv(path, encoding='utf-8-sig', dtype={k: str for k in ['record_id', 'cell_id', 'block_id', 'site_id', 'event_id']})


def save_csv(path, frame):
    path = Path(path)
    if path.exists():
        raise ValueError(f'Output already exists: {path}; choose a new version.')
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, encoding='utf-8-sig')


def reviewed_positives(frame):
    if 'label' not in frame or not frame.label.eq(1).all():
        raise ValueError('Expected reviewed positive rows only.')
    if 'location_quality' not in frame or not frame.location_quality.eq('point_supported').all():
        raise ValueError('Select reviewed point_supported locations; do not use commune centroids.')
    if 'uncertainty_m' not in frame:
        raise ValueError('Missing uncertainty_m.')
    uncertainty = pd.to_numeric(frame.uncertainty_m, errors='coerce')
    if not np.isfinite(uncertainty).all() or (uncertainty < 0).any():
        raise ValueError('Review nonnegative uncertainty_m for every positive.')
    if 'gis_status' not in frame or not frame.gis_status.eq('ok').all():
        raise ValueError('Review invalid/partial GIS rows before making the first baseline dataset.')
    if 'process_type' not in frame or not frame.process_type.eq('landslide').all():
        raise ValueError('Review process_type=landslide; debris/flood reports need separate review.')
    if 'location_role' not in frame or not frame.location_role.eq('initiation').all():
        raise ValueError('Review location_role=initiation; a damage/runout coordinate is not the source slope.')
    for key in ['site_id', 'event_id']:
        if key not in frame or frame[key].isna().any() or frame[key].astype(str).str.strip().eq('').any():
            raise ValueError(f'Review and fill {key}; use shared IDs for the same site/event.')
    if 'eligible_for_primary_model' not in frame or not frame.eligible_for_primary_model.astype(str).str.lower().eq('true').all():
        raise ValueError('Set eligible_for_primary_model=true only after reviewing location evidence and local raster variability.')


def predict_coordinates(bundle, gis, points, block_size=20000):
    expected = bundle.get('provenance', {}).get('gis')
    if expected is not None and gis.fingerprint() != expected:
        raise ValueError('GIS version differs from model provenance. Review/retrain before scoring.')
    return predict(bundle, gis.extract(points, block_size=block_size))


def parser():
    p = argparse.ArgumentParser(description='Pipeline nhạy cảm sạt lở tĩnh, chưa có mưa')
    p.add_argument('--config', type=Path, default=ROOT / 'configs' / 'default.json')
    commands = p.add_subparsers(dest='command', required=True)
    inventory = commands.add_parser('prepare-inventory', help='Tạo bảng bổ sung tọa độ; không tự geocode')
    inventory.add_argument('--input', type=Path, default=ROOT / 'data/raw/sat-lo-nui-tay-bac-2016-2026.json')
    inventory.add_argument('--output', type=Path, required=True)
    inspect = commands.add_parser('inspect-gis', help='Kiểm tra grid, NoData, AOI, mã danh mục')
    inspect.add_argument('--output', type=Path, required=True)
    for command in ['extract', 'split', 'sample-controls', 'train', 'evaluate', 'predict']:
        sub = commands.add_parser(command)
        sub.add_argument('--input', type=Path, required=True)
        sub.add_argument('--output', type=Path, required=True)
        if command in ['evaluate', 'predict']:
            sub.add_argument('--model', type=Path, required=True)
        if command == 'sample-controls':
            sub.add_argument('--regions', type=Path, required=True)
        if command == 'train':
            sub.add_argument('--epochs', type=int)
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    config_path = args.config.resolve()
    config = json.loads(config_path.read_text(encoding='utf-8-sig'))
    for key in ['gis_dir', 'aoi', 'block_size_m', 'seed', 'split_fractions', 'controls', 'training']:
        if key not in config:
            raise ValueError(f'Missing config key: {key}')
    if args.output.exists():
        raise ValueError(f'Output already exists: {args.output}; choose a new version.')
    command = args.command
    if command == 'prepare-inventory':
        result = prepare_inventory(args.input)
        save_csv(args.output, result)
        print(f'{len(result)} inventory rows; coordinates unresolved: {args.output}')
        return
    gis = None
    if command in ['inspect-gis', 'extract', 'split', 'sample-controls', 'predict']:
        gis = GIS(config_path.parent / config['gis_dir'], config['aoi'])
    if command == 'inspect-gis':
        report = dict(gis=gis.fingerprint(), aoi_cells=int(gis.aoi.sum()),
                      complete_valid_cells=int(gis.valid.sum()),
                      category_counts={k: {str(int(v)): int((gis.arrays[k][gis.valid] == v).sum())
                                           for v in allowed} for k, allowed in CATEGORIES.items()},
                      numeric_ranges={k: [float(np.nanmin(v[gis.aoi])), float(np.nanmax(v[gis.aoi]))]
                                      for k, v in gis.arrays.items() if k in NUMERIC},
                      units='elevation/distance: m; slope: degrees; SoilGrids: stored raster values (no implicit rescale)')
        write_json(args.output, report)
        print(f'GIS checked: {report["complete_valid_cells"]}/{report["aoi_cells"]} complete AOI cells')
        return
    frame = read_csv(args.input)
    if command == 'extract':
        result = gis.extract(frame, block_size=config['block_size_m'])
        save_csv(args.output, result)
        write_json(str(args.output) + '.gis.json', dict(gis=gis.fingerprint(), config=config,
                                                       input_hash=frame_hash(frame)))
        print(result.gis_status.value_counts().to_dict())
    elif command == 'split':
        reviewed_positives(frame)
        result, regions = partition(frame, gis.blocks(config['block_size_m']), seed=config['seed'],
                                    block_size=config['block_size_m'], fractions=config['split_fractions'])
        regions['gis'] = gis.fingerprint()
        save_csv(args.output, result)
        write_json(str(args.output) + '.regions.json', regions)
        print(f'Positive split counts: {regions["sample_counts"]}')
    elif command == 'sample-controls':
        reviewed_positives(frame)
        regions = json.loads(args.regions.read_text(encoding='utf-8-sig'))
        if regions['gis'] != gis.fingerprint() or regions['block_size'] != config['block_size_m']:
            raise ValueError('Region map GIS/block size differs from current config.')
        result = sample_controls(gis, frame, regions, seed=config['seed'], **config['controls'])
        save_csv(args.output, result)
        write_json(str(args.output) + '.gis.json', dict(gis=regions['gis'], config=config,
                                                       regions=regions, input_hash=frame_hash(frame),
                                                       dataset_sha256=file_hash(args.output)))
        write_json(str(args.output) + '.summary.json', split_summary(result))
        print(result.groupby(['split', 'label']).size().to_string())
    elif command == 'train':
        sidecar = Path(str(args.input) + '.gis.json')
        if not sidecar.exists():
            raise ValueError('Missing dataset .gis.json provenance; use sample-controls output.')
        provenance = json.loads(sidecar.read_text(encoding='utf-8-sig'))
        if file_hash(args.input) != provenance.get('dataset_sha256'):
            raise ValueError('Dataset checksum differs from frozen sampling output; rebuild a new version.')
        if {k: v for k, v in provenance['config'].items() if k != 'training'} != {k: v for k, v in config.items() if k != 'training'}:
            raise ValueError('Dataset config differs; keep original config or rebuild the dataset version.')
        params = {**config['training'], 'seed': config['seed']}
        if args.epochs is not None:
            params['epochs'] = args.epochs
        summary = train(frame, args.output, provenance=provenance, **params)
        write_json(args.output / 'configuration.json', dict(data_config=config, training=params))
        print(f'Selected {summary["selected_model"]} on validation. Test not evaluated. {args.output}')
    elif command == 'evaluate':
        bundle = load_bundle(args.model)
        # Whole frozen dataset is accepted for convenience; only test is passed to evaluation.
        if 'split' not in frame:
            raise ValueError('Missing split column.')
        report, prediction = evaluate(bundle, frame.loc[frame.split == 'test'].copy())
        args.output.mkdir(parents=True, exist_ok=False)
        write_json(args.output / 'metrics.json', report)
        save_csv(args.output / 'predictions.csv', prediction)
        print(f'Test scored: {report["n_scored"]}/{report["n_total"]}; metrics conditional on pseudo-labels.')
    elif command == 'predict':
        result = predict_coordinates(load_bundle(args.model), gis, frame, config['block_size_m'])
        save_csv(args.output, result)
        print(result.prediction_status.value_counts().to_dict())


if __name__ == '__main__':
    main()
