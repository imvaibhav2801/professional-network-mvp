"""Receives browser-side crashes so they reach the same monitoring as server errors (Sentry when configured, logs otherwise)."""
import logging
from fastapi import APIRouter, Request
from pydantic import BaseModel, Field
from app.core import ratelimit
from app.core.config import settings

router = APIRouter(prefix="/client-errors", tags=["Monitoring"])
log = logging.getLogger("crosslore.client")


class ClientError(BaseModel):
    message: str = Field(max_length=500)
    stack: str = Field(default="", max_length=4000)
    url: str = Field(default="", max_length=300)
    digest: str = Field(default="", max_length=80)


@router.post("", status_code=202)
def report(payload: ClientError, request: Request):
    ip = request.client.host if request.client else "unknown"
    ratelimit.check(f"clienterr:{ip}", 10, 600)
    log.error("client error at %s: %s (digest %s)\n%s", payload.url, payload.message, payload.digest, payload.stack)
    if settings.sentry_dsn:
        import sentry_sdk
        with sentry_sdk.new_scope() as scope:
            scope.set_tag("source", "browser")
            scope.set_extra("url", payload.url)
            scope.set_extra("stack", payload.stack)
            sentry_sdk.capture_message(f"[browser] {payload.message}", level="error")
    return {"ok": True}
