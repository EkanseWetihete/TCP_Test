import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr

from config.settings import SmtpSettings


class EmailSendError(RuntimeError):
    pass


class SmtpMailer:
    def __init__(self, settings: SmtpSettings) -> None:
        self.settings = settings

    def send_email(self, to_email: str, subject: str, body: str) -> None:
        missing_fields = self.settings.missing_fields()
        if missing_fields:
            raise EmailSendError(
                "Missing SMTP settings: " + ", ".join(missing_fields)
            )

        message = EmailMessage()
        message["From"] = formataddr((self.settings.from_name, self.settings.from_email))
        message["To"] = to_email
        message["Subject"] = subject
        message.set_content(body)

        context = ssl.create_default_context()

        try:
            if self.settings.use_ssl:
                with smtplib.SMTP_SSL(
                    self.settings.host,
                    self.settings.port,
                    timeout=self.settings.timeout_seconds,
                    context=context,
                ) as smtp:
                    smtp.login(self.settings.username, self.settings.password)
                    smtp.send_message(message)
                return

            with smtplib.SMTP(
                self.settings.host,
                self.settings.port,
                timeout=self.settings.timeout_seconds,
            ) as smtp:
                smtp.ehlo()
                if self.settings.use_starttls:
                    smtp.starttls(context=context)
                    smtp.ehlo()
                smtp.login(self.settings.username, self.settings.password)
                smtp.send_message(message)
        except (smtplib.SMTPException, OSError) as exc:
            raise EmailSendError(f"SMTP send failed: {exc}") from exc