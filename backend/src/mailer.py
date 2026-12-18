"""Send approved replies to customers by email (optional SMTP settings)."""
import smtplib
from email.message import EmailMessage

from src import config


class MailError(RuntimeError):
    """Raised when the reply email cannot be sent."""


def is_configured() -> bool:
    return bool(config.SMTP_HOST)


def send_reply(to_email: str, subject: str, body: str) -> bool:
    """Send one reply email. Raises MailError on failure."""
    if not is_configured():
        raise MailError("SMTP is not configured.")
    message = EmailMessage()
    message["From"] = config.SMTP_FROM
    message["To"] = to_email
    message["Subject"] = f"Re: {subject}"
    message.set_content(body)
    try:
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=15) as server:
            if config.SMTP_STARTTLS:
                server.starttls()
            if config.SMTP_USER:
                server.login(config.SMTP_USER, config.SMTP_PASSWORD)
            server.send_message(message)
    except (smtplib.SMTPException, OSError) as exc:
        raise MailError(f"Email send failed: {exc}") from exc
    return True
