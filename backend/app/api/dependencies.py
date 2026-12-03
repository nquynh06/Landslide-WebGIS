from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Path
from sqlalchemy.orm import Session

from app.core.database import SessionLocal, engine


def get_db() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session


Database = Annotated[Session, Depends(get_db)]


def get_prediction_db() -> Iterator[Session]:
    # Fingerprint checks and pixel extraction must share one consistent snapshot.
    with SessionLocal(bind=engine.execution_options(isolation_level='REPEATABLE READ')) as session:
        yield session


PredictionDatabase = Annotated[Session, Depends(get_prediction_db)]
ResourceId = Annotated[int, Path(ge=-(2**63), le=2**63 - 1)]
