"""Run one research stage using configs/workflow.json."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
STAGES = {'prepare': 'Prepare GIS', 'rainfall': 'Ghép mưa CMORPH',
          'train': 'Train model', 'predict': 'Predict'}
PATH_FIELDS = {'runtime': ['qgis_python'], 'gis': ['directory', 'aoi'],
    'prepare': ['inventory', 'known_inventory', 'output'],
    'rainfall': ['input', 'output', 'cache', 'daily'],
    'train': ['dataset', 'output', 'reports'], 'predict': ['input', 'model', 'output']}


def resolve_path(value):
    path = Path(value).expanduser()
    return (path if path.is_absolute() else ROOT/path).resolve()


def load_config(path=None):
    path = Path(path) if path is not None else ROOT/'configs/workflow.json'
    try:
        config = json.loads(path.read_text(encoding='utf-8-sig'))
    except json.JSONDecodeError as exc:
        raise ValueError(f'JSON lỗi tại {path}, dòng {exc.lineno}: {exc.msg}') from exc
    if not isinstance(config, dict):
        raise ValueError('Workflow config phải là một JSON object.')
    for section, fields in PATH_FIELDS.items():
        if not isinstance(config.get(section), dict):
            raise ValueError(f'Thiếu mục cấu hình: {section}')
        for key in fields:
            value = config[section].get(key)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f'{section}.{key} phải là đường dẫn/chuỗi không trống.')
    for key, minimum, maximum in [('radius_m', 500, 5000), ('coverage', 0, 1)]:
        try:
            value = float(config['prepare'][key])
        except (KeyError, TypeError, ValueError):
            raise ValueError(f'prepare.{key} phải là số.') from None
        if not math.isfinite(value) or not minimum <= value <= maximum or value == 0:
            raise ValueError(f'prepare.{key} nằm ngoài phạm vi cho phép: {minimum}–{maximum}.')
    workers = config['rainfall'].get('workers')
    if type(workers) is not int or not 1 <= workers <= 8:
        raise ValueError('rainfall.workers phải là số nguyên từ 1 đến 8.')
    return config


def build_command(config, stage):
    if stage not in STAGES:
        raise ValueError(f'Bước không được hỗ trợ: {stage}')
    options = config[stage]
    script = 'cmorph_rainfall.py' if stage == 'rainfall' else 'region_experiment.py'
    command = [sys.executable, '-B', str(ROOT/script)]
    if stage != 'rainfall':
        command.append(stage)
    mapping = {'prepare': {'inventory': 'input', 'known_inventory': 'known-inventory', 'output': 'output'},
               'rainfall': {k: k for k in ['input', 'output', 'cache', 'daily']},
               'train': {k: k for k in ['dataset', 'output', 'reports']},
               'predict': {k: k for k in ['input', 'model', 'output']}}
    for key, flag in mapping[stage].items():
        command.extend(['--'+flag, str(resolve_path(options[key]))])
    if stage == 'prepare':
        command.extend(['--radius-m', str(options['radius_m']), '--coverage', str(options['coverage'])])
    if stage in {'prepare', 'predict'}:
        command.extend(['--gis-dir', str(resolve_path(config['gis']['directory'])), '--aoi', config['gis']['aoi']])
    if stage == 'rainfall':
        command.extend(['--workers', str(options['workers'])])
    return command


def stage_paths(config, stage):
    options = config[stage]
    if stage == 'prepare':
        inputs = [resolve_path(options[k]) for k in ['inventory', 'known_inventory']]
    elif stage in {'rainfall', 'train'}:
        directory = resolve_path(options['input' if stage == 'rainfall' else 'dataset'])
        inputs = [directory/'dataset.csv', directory/'manifest.json']
    else:
        inputs = [resolve_path(options[k]) for k in ['input', 'model']]
    if stage in {'prepare', 'predict'}:
        inputs.extend([resolve_path(config['gis']['directory']),
                       resolve_path(config['gis']['directory'])/config['gis']['aoi']])
    outputs = [resolve_path(options['output'])]
    if stage == 'train':
        outputs.append(resolve_path(options['reports']))
    if stage == 'rainfall':
        outputs.append(resolve_path(options['daily']))
    return inputs, outputs


def show_paths(config):
    runtime = resolve_path(os.environ.get('LANDSLIDE_QGIS_PYTHON') or config['runtime']['qgis_python'])
    print(f'Gốc đường dẫn: {ROOT}\nQGIS Python: {runtime} [{"có" if runtime.is_file() else "THIẾU"}]')
    for stage, label in STAGES.items():
        print(f'\n{label}:')
        inputs, outputs = stage_paths(config, stage)
        for path in inputs:
            print(f'  Input [{"có" if path.exists() else "THIẾU"}]: {path}')
        for path in outputs:
            print(f'  Output [{"ĐÃ TỒN TẠI, cần đổi tên" if path.exists() else "mới"}]: {path}')
    print('\nCheck chỉ kiểm tra đường dẫn; model và CSV query có thể chưa có trước bước train/predict.')


def run_stage(config, stage, dry_run=False):
    command = build_command(config, stage)
    print(f'\n{STAGES[stage]}:\n{subprocess.list2cmdline(command)}', flush=True)
    if dry_run:
        print('Chỉ xem lệnh; chưa chạy hoặc tạo output.')
        return 0
    inputs, outputs = stage_paths(config, stage)
    for path in inputs:
        if not path.exists():
            raise FileNotFoundError(f'Thiếu input: {path}. Sửa configs/workflow.json.')
    if len(set(outputs)) != len(outputs):
        raise ValueError('Các đường dẫn output của cùng bước phải khác nhau.')
    for path in outputs:
        if path.exists():
            raise FileExistsError(f'Output đã tồn tại: {path}. Đổi phiên bản trong configs/workflow.json.')
    environment = {**os.environ, 'PYTHONUTF8': '1', 'PYTHONIOENCODING': 'utf-8'}
    return subprocess.run(command, cwd=ROOT, env=environment, check=False).returncode


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', nargs='?', choices=['check', *STAGES])
    parser.add_argument('--dry-run', action='store_true', help='Chỉ in lệnh, không chạy bước xử lý.')
    args = parser.parse_args(argv)
    config = load_config()
    if args.stage == 'check':
        show_paths(config)
        return 0
    if args.stage:
        return run_stage(config, args.stage, args.dry_run)
    while True:
        print('\n=== RESEARCH WORKFLOW ===\nConfig: '+str(ROOT/'configs/workflow.json'))
        print('1. Kiểm tra đường dẫn\n2. Prepare GIS\n3. Ghép mưa CMORPH\n4. Train model\n5. Predict\n0. Thoát')
        choice = input('Chọn một bước: ').strip()
        if choice == '0':
            return 0
        if choice not in {'1', '2', '3', '4', '5'}:
            print('Chọn số từ 0 đến 5.')
            continue
        # Reload for each choice so edits made while the menu is open take effect.
        try:
            config = load_config()
            if choice == '1':
                show_paths(config)
            else:
                status = run_stage(config, list(STAGES)[int(choice)-2], args.dry_run)
                print(f'Bước vừa chọn kết thúc, mã thoát: {status}.')
        except (ValueError, OSError) as exc:
            print(f'Lỗi: {exc}', file=sys.stderr)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
    try:
        raise SystemExit(main())
    except (ValueError, OSError) as exc:
        print(f'Lỗi: {exc}', file=sys.stderr)
        raise SystemExit(1)
