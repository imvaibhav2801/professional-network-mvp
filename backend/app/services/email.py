import logging
import smtplib
from email.message import EmailMessage
from app.core.config import settings

log = logging.getLogger("crosslore.email")

def send_email(to: str, subject: str, body: str, headers: dict[str, str] | None = None) -> bool:
    """Send a plain-text email. Returns False when SMTP is not configured or sending fails.
    Message bodies contain one-time links, so they are never logged."""
    if not settings.smtp_host:
        log.info("Email not sent because SMTP is not configured: %s", subject)
        return False
    message = EmailMessage()
    message["From"] = settings.smtp_from
    message["To"] = to
    message["Subject"] = subject
    for name, value in (headers or {}).items():
        message[name] = value
    message.set_content(body)
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
            smtp.starttls()
            if settings.smtp_user:
                smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(message)
        return True
    except Exception:  # network or credential problems must not break the request
        log.exception("Could not send email: %s", subject)
        return False
