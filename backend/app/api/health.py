from fastapi import APIRouter, Response
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db import engine

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check():
    """Liveness probe: the process is running."""
    return {"status": "ok"}


@router.get("/ready")
def readiness_check(response: Response):
    """Readiness probe: verify the application can reach its primary database."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        response.status_code = 503
        return {"status": "not_ready", "checks": {"database": "unavailable"}}

    return {"status": "ready", "checks": {"database": "ok"}}
