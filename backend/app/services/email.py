"""Durable transactional email enqueueing. Delivery is handled by app.workers.email_worker."""
import logging
from app.db import SessionLocal
from app.models import EmailOutbox

log = logging.getLogger("crosslore.email")

def send_email(to: str, subject: str, body: str) -> bool:
    """Queue email durably; True means accepted into the database outbox, not delivered."""
    if not to or not subject or not body:
        return False
    try:
        with SessionLocal() as db:
            db.add(EmailOutbox(recipient=to[:255], subject=subject[:255], body=body, status="pending"))
            db.commit()
        return True
    except Exception:
        log.exception("Could not enqueue email")
        return False
