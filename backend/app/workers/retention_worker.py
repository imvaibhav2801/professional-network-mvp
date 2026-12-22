"""Conservative retention task. Run daily as a scheduled job from the backend directory."""
import logging
from datetime import datetime, timedelta, timezone
from sqlalchemy import delete, or_
from app.db import SessionLocal
from app.models import EmailOutbox, EmailToken

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("crosslore.retention")

def run_retention():
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        tokens = db.execute(delete(EmailToken).where(or_(EmailToken.expires_at < now - timedelta(days=30), EmailToken.used_at < now - timedelta(days=30)))).rowcount or 0
        emails = db.execute(delete(EmailOutbox).where(
            EmailOutbox.created_at < now - timedelta(days=90),
            EmailOutbox.status.in_(("sent", "failed"))
        )).rowcount or 0
        db.commit()
    log.info("Retention completed: %s expired email tokens, %s terminal email records purged", tokens, emails)
    return {"expired_email_tokens": tokens, "terminal_email_records": emails}

if __name__ == "__main__":
    run_retention()
