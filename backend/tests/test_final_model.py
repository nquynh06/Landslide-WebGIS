import csv
import math
import io
import json
import runpy
import sys
from types import SimpleNamespace
from pathlib import Path

import pytest

from app.core.config import PROJECT_ROOT
from app.services.regional_prediction import run_model


def test_worker_rejects_projection_rounding_drift(monkeypatch):
    class SpatialReference:
        def ImportFromEPSG(self, code):
            pass
        def SetAxisMappingStrategy(self, strategy):
            pass
    projection = SimpleNamespace(TransformPoint=lambda *args: (355428.53719999996, 2351515.8162, 0))
    fake_osr = SimpleNamespace(UseExceptions=lambda: None, SpatialReference=SpatialReference,
        OAMS_TRADITIONAL_GIS_ORDER=0, CoordinateTransformation=lambda *args: projection)
    monkeypatch.setitem(sys.modules, 'osgeo', SimpleNamespace(osr=fake_osr))
    monkeypatch.setattr(sys, 'path', sys.path.copy())
    monkeypatch.setattr(sys, 'stdin', io.StringIO(json.dumps({'operation':'project','rows':[]})))
    worker = runpy.run_path(str(PROJECT_ROOT / 'backend/scripts/predict_landslide.py'))
    with pytest.raises(ValueError, match='projection'):
        worker['main']()


def test_projection_matches_frozen_boundary_control_point():
    dataset = PROJECT_ROOT / 'research/data/processed/r3500_cmorph_v1/dataset.csv'
    if not dataset.is_file():
        pytest.skip('Local research dataset is not distributed with the backend.')
    with dataset.open(encoding='utf-8-sig', newline='') as stream:
        point = next(row for row in csv.DictReader(stream) if row['record_id'] == 'control-region-698:613')
    result = run_model([{'longitude': float(point['longitude']), 'latitude': float(point['latitude'])}],
                       operation='project')[0]
    assert result['x'] == float(point['x'])
    assert result['y'] == float(point['y'])


def test_final_model_reproduces_saved_lr_test_scores():
    dataset = PROJECT_ROOT / 'research/data/processed/r3500_cmorph_v1/dataset.csv'
    if not dataset.is_file():
        pytest.skip('Local research dataset is not distributed with the backend.')
    with dataset.open(encoding='utf-8-sig', newline='') as stream:
        points = {r['record_id']: r for r in csv.DictReader(stream)}
    with (PROJECT_ROOT / 'research/final/reports/test_predictions.csv').open(
        encoding='utf-8-sig', newline=''
    ) as stream:
        expected = list(csv.DictReader(stream))
    from app.core.feature_contract import MODEL_FEATURES
    rows = [{name: float(points[r['record_id']][name]) for name in MODEL_FEATURES} for r in expected]
    actual = run_model(rows)
    assert len(actual) == len(expected) == 36
    for result, saved in zip(actual, expected):
        assert math.isclose(result['score'], float(saved['score']), abs_tol=1e-12)
        assert result['predicted_label'] == int(float(saved['predicted_label']))
