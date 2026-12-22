"""Run with: python -m app.workers.email_worker. Keep as a separate Render background worker."""
import logging
import smtplib
import time
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from sqlalchemy import select
from app.core.config import settings
from app.db import SessionLocal
from app.models import EmailOutbox

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("crosslore.email_worker")

def deliver_one() -> bool:
    if not settings.smtp_host:
        log.warning("SMTP is not configured; queue remains untouched.")
        return False
    with SessionLocal() as db:
        stmt = select(EmailOutbox).where(
            EmailOutbox.status.in_(("pending", "retry")),
            EmailOutbox.next_attempt_at <= datetime.now(timezone.utc)
        ).order_by(EmailOutbox.created_at).with_for_update(skip_locked=True).limit(1)
        row = db.scalar(stmt)
        if row is None:
            return False
        row.status = "sending"
        row.attempts += 1
        db.commit()
        email_id, recipient, subject, body, attempts, max_attempts = row.id, row.recipient, row.subject, row.body, row.attempts, row.max_attempts
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = settings.smtp_from, recipient, subject
    message.set_content(body)
    error = ""
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as smtp:
            smtp.starttls()
            if settings.smtp_user:
                smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(message)
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"[:500]
    with SessionLocal() as db:
        row = db.get(EmailOutbox, email_id)
        if not row:
            return True
        if error:
            row.last_error = error
            if attempts >= max_attempts:
                row.status = "failed"
            else:
                row.status = "retry"
                row.next_attempt_at = datetime.now(timezone.utc) + timedelta(seconds=min(3600, 30 * (2 ** min(attempts - 1, 7))))
        else:
            row.status = "sent"
            row.sent_at = datetime.now(timezone.utc)
            row.last_error = ""
            row.body = ""  # discard sensitive one-time links after successful delivery
        db.commit()
    if error:
        log.error("Email %s delivery failed (attempt %s): %s", email_id, attempts, error)
    return True

def main():
    while True:
        try:
            worked = deliver_one()
        except Exception:
            log.exception("Email worker iteration failed")
            worked = False
        if not worked:
            time.sleep(5)

if __name__ == "__main__":
    main()
