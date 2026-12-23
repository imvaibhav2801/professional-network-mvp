"""Durable transactional email enqueueing. Delivery is handled by app.workers.email_worker."""
import logging
from app.db import SessionLocal
from app.models import EmailOutbox, EmailOutboxHeader

log = logging.getLogger("crosslore.email")

def send_email(to: str, subject: str, body: str, headers: dict[str, str] | None = None) -> bool:
    """Queue email durably; True means accepted into the database outbox, not delivered.
    `headers` are extra mail headers, such as List-Unsubscribe; the worker adds them when it sends."""
    if not to or not subject or not body:
        return False
    try:
        with SessionLocal() as db:
            row = EmailOutbox(recipient=to[:255], subject=subject[:255], body=body, status="pending")
            db.add(row)
            db.flush()
            for name, value in (headers or {}).items():
                db.add(EmailOutboxHeader(outbox_id=row.id, name=name[:60], value=value[:600]))
            db.commit()
        return True
    except Exception:
        log.exception("Could not enqueue email")
        return False
