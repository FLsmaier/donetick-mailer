import logging
import smtplib
from email.message import EmailMessage

from donetick_mailer.config import Settings

logger = logging.getLogger(__name__)


class MailError(Exception):
    """SMTP could not be used."""


class Mailer:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def check(self) -> None:
        """Connect and log in. No message is sent."""
        try:
            with self._open() as smtp:
                smtp.login(self._settings.smtp_username, self._settings.smtp_password)
                smtp.noop()
        except (OSError, smtplib.SMTPException) as exc:
            logger.error("SMTP login failed: %s", exc)
            raise MailError("SMTP login failed") from exc
        logger.info("SMTP login ok")

    def send(self, recipient: str, subject: str, body: str) -> None:
        message = EmailMessage()
        message["From"] = self._settings.smtp_from
        message["To"] = recipient
        message["Subject"] = subject
        message.set_content(body)

        last_error: Exception | None = None
        for attempt in (1, 2):
            try:
                with self._open() as smtp:
                    smtp.login(
                        self._settings.smtp_username, self._settings.smtp_password
                    )
                    smtp.send_message(message)
                return
            except (OSError, smtplib.SMTPException) as exc:
                last_error = exc
                if attempt == 1:
                    logger.warning("Sending email failed, retrying: %s", exc)
                else:
                    logger.error("Sending email failed: %s", exc)
        raise MailError("Could not send email") from last_error

    def _open(self) -> smtplib.SMTP:
        host = self._settings.smtp_host
        port = self._settings.smtp_port
        if self._settings.smtp_security == "ssl":
            return smtplib.SMTP_SSL(host, port, timeout=30)
        smtp = smtplib.SMTP(host, port, timeout=30)
        try:
            if self._settings.smtp_security == "starttls":
                smtp.starttls()
        except OSError, smtplib.SMTPException:
            smtp.close()
            raise
        return smtp
