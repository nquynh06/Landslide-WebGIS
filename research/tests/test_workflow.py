"""Config paths and explicit stage dispatch; no inventory processing or training."""
import json
from pathlib import Path
import sys

import pytest

import workflow


@pytest.fixture
def configured(tmp_path, monkeypatch):
    root = tmp_path/'research có dấu'; root.mkdir()
    monkeypatch.setattr(workflow, 'ROOT', root)
    config = dict(runtime=dict(qgis_python='bin/python-qgis.bat'),
        gis=dict(directory='gis', aoi='study.geojson'),
        prepare=dict(inventory='input/inventory.csv', known_inventory='../known.csv',
                     radius_m=3500, coverage=.9, output='out/prepared'),
        rainfall=dict(input='input/reviewed', output='out/rainfall', cache='cache/cmorph',
                      daily='out/daily.csv', workers=4),
        train=dict(dataset='input/with_rain', output='out/models', reports='out/reports'),
        predict=dict(input='input/query.csv', model='input/model.joblib', output='out/predictions.csv'))
    for name in ['bin/python-qgis.bat', 'gis/study.geojson', 'input/inventory.csv',
                 'input/reviewed/dataset.csv', 'input/reviewed/manifest.json',
                 'input/with_rain/dataset.csv', 'input/with_rain/manifest.json',
                 'input/query.csv', 'input/model.joblib']:
        p = root/name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text('fixture')
    (root.parent/'known.csv').write_text('fixture')
    # Real subprocess execution records the chosen stage, without fitting anything.
    (root/'region_experiment.py').write_text(
        'import json,sys\nfrom pathlib import Path\n'
        'Path(__file__).with_name("launched.json").write_text(json.dumps(sys.argv[1:]))\n', encoding='utf-8')
    path = root/'configs/workflow.json'; path.parent.mkdir()
    path.write_text(json.dumps(config), encoding='utf-8-sig')
    return root, path, config


def test_config_resolves_paths_from_research_not_current_directory(configured, monkeypatch, tmp_path):
    root, path, _ = configured
    elsewhere = tmp_path/'elsewhere'; elsewhere.mkdir(); monkeypatch.chdir(elsewhere)
    config = workflow.load_config(path)
    command = workflow.build_command(config, 'prepare')
    assert command[:4] == [sys.executable, '-B', str(root/'region_experiment.py'), 'prepare']
    assert command[command.index('--input')+1] == str(root/'input/inventory.csv')
    assert command[command.index('--known-inventory')+1] == str(root.parent/'known.csv')
    assert float(command[command.index('--radius-m')+1]) == 3500
    assert command[command.index('--gis-dir')+1] == str(root/'gis')
    assert command[command.index('--aoi')+1] == 'study.geojson'


def test_one_stage_dispatch_never_runs_training_after_prepare(configured):
    root, path, _ = configured
    assert workflow.run_stage(workflow.load_config(path), 'prepare') == 0
    launched = json.loads((root/'launched.json').read_text())
    assert launched[0] == 'prepare'
    assert '--dataset' not in launched
    assert not (root/'out/models').exists()


def test_dry_run_train_does_not_start_subprocess_or_create_outputs(configured, monkeypatch, capsys):
    root, path, _ = configured
    import subprocess
    monkeypatch.setattr(subprocess, 'run', lambda *a, **k: pytest.fail('Dry-run must not execute a child'))
    assert workflow.run_stage(workflow.load_config(path), 'train', dry_run=True) == 0
    assert str(root/'input/with_rain') in capsys.readouterr().out
    assert not (root/'out/models').exists() and not (root/'out/reports').exists()


def test_existing_output_and_missing_input_stop_before_child(configured):
    root, path, _ = configured
    config = workflow.load_config(path)
    (root/'out/models').mkdir(parents=True)
    with pytest.raises(FileExistsError):
        workflow.run_stage(config, 'train')
    assert not (root/'launched.json').exists()
    (root.parent/'known.csv').unlink()
    with pytest.raises(FileNotFoundError):
        workflow.run_stage(config, 'prepare')
    assert not (root/'launched.json').exists()


def test_menu_executes_only_the_selected_stage(configured, monkeypatch):
    root, _, _ = configured
    answers = iter(['2', '0'])
    monkeypatch.setattr('builtins.input', lambda *args: next(answers))
    assert workflow.main([]) == 0
    assert json.loads((root/'launched.json').read_text())[0] == 'prepare'
    assert not (root/'out/models').exists()


@pytest.mark.parametrize('section,key,value', [
    ('prepare', 'radius_m', 0), ('prepare', 'coverage', 1.1),
    ('rainfall', 'workers', 0), ('train', 'dataset', ''),
])
def test_invalid_settings_have_clear_errors(configured, section, key, value):
    _, path, config = configured
    config[section][key] = value
    path.write_text(json.dumps(config), encoding='utf-8')
    with pytest.raises(ValueError, match=key):
        workflow.load_config(path)
