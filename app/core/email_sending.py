import logging
import smtplib
from email.message import EmailMessage

from app.core.config import settings

logger = logging.getLogger(__name__)


def send_email(to_email: str, subject: str, body_text: str) -> bool:
    """Send plain-text email via SMTP. Returns False if SMTP is not configured or send fails."""
    if not settings.smtp_host.strip():
        logger.warning("SMTP not configured; skipping email to %s: %s", to_email, subject)
        return False

    from_addr = settings.smtp_from.strip() or settings.smtp_user
    if not from_addr:
        logger.error("SMTP_FROM or SMTP_USER required when SMTP_HOST is set")
        return False

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = to_email
    msg.set_content(body_text)

    try:
        if settings.smtp_port == 465:
            with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=30) as smtp:
                if settings.smtp_user:
                    smtp.login(settings.smtp_user, settings.smtp_password)
                smtp.send_message(msg)
        else:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30) as smtp:
                if settings.smtp_use_tls:
                    smtp.starttls()
                if settings.smtp_user:
                    smtp.login(settings.smtp_user, settings.smtp_password)
                smtp.send_message(msg)
        return True
    except OSError as e:
        logger.exception("SMTP send failed: %s", e)
        return False
