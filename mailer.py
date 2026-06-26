from __future__ import annotations

import json
import os
import smtplib
import ssl
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path


class Mailer:
    def __init__(self, root: Path):
        self.provider = os.getenv("LOOPUK_MAIL_PROVIDER", "file").lower()
        self.from_email = os.getenv("LOOPUK_MAIL_FROM", "LoopUK <no-reply@loopuk.local>")
        self.smtp_host = os.getenv("LOOPUK_SMTP_HOST", "")
        self.smtp_port = int(os.getenv("LOOPUK_SMTP_PORT", "465"))
        self.smtp_username = os.getenv("LOOPUK_SMTP_USERNAME", "")
        self.smtp_password = os.getenv("LOOPUK_SMTP_PASSWORD", "")
        self.smtp_use_ssl = os.getenv("LOOPUK_SMTP_USE_SSL", "true").lower() in {"1", "true", "yes"}
        self.outbox = root / "data" / "email-outbox"
        self.outbox.mkdir(parents=True, exist_ok=True)

    @property
    def is_development(self) -> bool:
        return self.provider != "smtp"

    def send(self, to_email: str, subject: str, text: str, html: str | None = None) -> dict:
        if self.provider == "smtp":
            return self._send_smtp(to_email, subject, text, html)
        return self._write_file(to_email, subject, text, html)

    def _send_smtp(self, to_email: str, subject: str, text: str, html: str | None) -> dict:
        if not self.smtp_host or not self.smtp_username or not self.smtp_password:
            raise RuntimeError("SMTP 邮件配置不完整")
        message = EmailMessage()
        message["From"] = self.from_email
        message["To"] = to_email
        message["Subject"] = subject
        message.set_content(text)
        if html:
            message.add_alternative(html, subtype="html")
        if self.smtp_use_ssl:
            with smtplib.SMTP_SSL(
                self.smtp_host, self.smtp_port, context=ssl.create_default_context(), timeout=20
            ) as client:
                client.login(self.smtp_username, self.smtp_password)
                client.send_message(message)
        else:
            with smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=20) as client:
                client.starttls(context=ssl.create_default_context())
                client.login(self.smtp_username, self.smtp_password)
                client.send_message(message)
        return {"provider": "smtp", "status": "sent"}

    def _write_file(self, to_email: str, subject: str, text: str, html: str | None) -> dict:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
        path = self.outbox / f"{timestamp}.json"
        path.write_text(
            json.dumps(
                {
                    "to": to_email,
                    "from": self.from_email,
                    "subject": subject,
                    "text": text,
                    "html": html,
                    "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        return {"provider": "file", "status": "written", "path": str(path)}


def create_mailer(root: Path) -> Mailer:
    return Mailer(root)
