"""Sending email (care reminders and important notifications).

If SMTP_HOST is empty the message is only written to the log, so the app works
in development without an email account.
"""
import logging
import smtplib
from email.message import EmailMessage

from app.core.config import settings

logger = logging.getLogger("app.mailer")


def send_email(to: str, subject: str, body: str) -> bool:
    """Send a plain-text email. Returns True if it was handed to the SMTP server."""
    if not settings.smtp_host:
        logger.info("Email (not sent, SMTP not configured) to=%s subject=%s", to, subject)
        return False

    message = EmailMessage()
    message["From"] = settings.smtp_from
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as smtp:
            if settings.smtp_use_tls:
                smtp.starttls()
            if settings.smtp_user:
                smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(message)
        return True
    except (smtplib.SMTPException, OSError):
        logger.exception("Could not send email to %s", to)
        return False
