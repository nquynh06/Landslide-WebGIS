import json
import logging
import os
import subprocess
import sys

from fastapi import HTTPException

from app.core.config import BACKEND_ROOT, settings

logger = logging.getLogger(__name__)


def run_model(rows: list[dict], *, operation: str = "predict") -> list[dict]:
    python = str(settings.prediction_python_path or sys.executable)
    try:
        result = subprocess.run(
            [python, '-B', str(BACKEND_ROOT / 'scripts/predict_landslide.py')],
            input=json.dumps({'model': str(settings.model_bundle_path), 'rows': rows, 'operation': operation}, allow_nan=False),
            encoding='utf-8', capture_output=True, check=True,
            timeout=settings.prediction_timeout_seconds,
            env={**os.environ, 'PYTHONUTF8': '1', 'PYTHONIOENCODING': 'utf-8'},
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
        )
        output = json.loads(result.stdout)
        if not isinstance(output, list) or len(output) != len(rows):
            raise ValueError('Invalid model response.')
        return output
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        logger.warning('LR inference failed: %s; %s', exc, getattr(exc, 'stderr', ''))
        raise HTTPException(status_code=503, detail={
            'code': 'MODEL_UNAVAILABLE',
            'message': 'LR model runtime failed or timed out; check dependencies and server log.',
        }) from exc


def project_point(longitude: float, latitude: float) -> tuple[float, float]:
    # Use the training GDAL transform: single-ULP CRS differences can flip edge cells.
    point = run_model([{'longitude': longitude, 'latitude': latitude}], operation='project')[0]
    return point['x'], point['y']
