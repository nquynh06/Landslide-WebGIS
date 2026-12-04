"""Stream measured scan progress; the worker owns its database snapshot until it exits."""
from contextlib import contextmanager
import json
import logging
from queue import Queue, Empty, Full
from threading import Event, Thread

from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError

from app.api.dependencies import get_prediction_db
from app.schemas.predictions import RegionPredictionRequest, RegionPredictionOut
from app.services.province_prediction import predict_provinces

logger = logging.getLogger(__name__)


class ScanCancelled(Exception):
    pass


def iter_prediction_events(payload: RegionPredictionRequest):
    messages = Queue(maxsize=32)
    cancelled = Event()

    def publish(message):
        while not cancelled.is_set():
            try:
                messages.put(message, timeout=0.2)
                return
            except Full:
                continue
        raise ScanCancelled()

    def progress(data):
        publish({'type': 'progress', 'data': data})

    def worker():
        try:
            with contextmanager(get_prediction_db)() as db:
                result = predict_provinces(db, payload.prediction_date, payload.province,
                                          payload.limit, on_progress=progress)
                data = RegionPredictionOut.model_validate(result).model_dump(mode='json')
                publish({'type': 'result', 'data': data})
        except ScanCancelled:
            pass
        except HTTPException as error:
            detail = error.detail if isinstance(error.detail, dict) else {'message': str(error.detail)}
            if not cancelled.is_set():
                publish({'type': 'error', 'error': detail})
        except Exception as error:
            logger.warning('Province scan stream failed: %s', type(error).__name__)
            if not cancelled.is_set():
                publish({'type': 'error', 'error': {
                    'code': 'DATABASE_UNAVAILABLE' if isinstance(error, SQLAlchemyError) else 'SCAN_FAILED',
                    'message': 'Không hoàn tất được quét vùng. Vui lòng thử lại.',
                }})

    Thread(target=worker, name='province-scan', daemon=True).start()
    try:
        while True:
            try:
                message = messages.get(timeout=10)
            except Empty:
                yield '{"type":"heartbeat"}\n'
                continue
            yield json.dumps(message, ensure_ascii=False, allow_nan=False) + '\n'
            if message['type'] in ('result', 'error'):
                break
    finally:
        cancelled.set()
