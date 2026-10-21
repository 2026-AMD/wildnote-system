# Microservice Module: email.py
"""OTP email delivery.

Default (``AUTH_DEV_MODE=1``): the code is printed to the server console —
this mirrors the frontend dev driver behaviour so the team can test the
whole flow without SMTP credentials. When SMTP settings are provided and
dev mode is off, the message is sent for real via a background task.
"""
from __future__ import annotations

import logging
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage

from fastapi import BackgroundTasks

from app import config

logger = logging.getLogger("wildnote.auth.email")

_TEMPLATES = {
    "signup": {
        "subject": "Verify your Wildnote email",
        "body": (
            "Hi {name},\n\n"
            "Welcome to Wildnote! Your verification code is: {code}\n\n"
            "It expires in {ttl_minutes} minutes. If you did not create "
            "this account, you can ignore this email.\n\n"
            "— The Wildnote team"
        ),
    },
    "reset": {
        "subject": "Reset your Wildnote password",
        "body": (
            "Hi {name},\n\n"
            "Use this code to reset your password: {code}\n\n"
            "It expires in {ttl_minutes} minutes. If you did not request "
            "a password reset, you can safely ignore this email.\n\n"
            "— The Wildnote team"
        ),
    },
}


@dataclass
class OutgoingEmail:
    to: str
    purpose: str
    subject: str
    body: str
    code: str


# In-memory log of generated OTP emails — handy in dev and used by the
# test-suite to read the code without a real mailbox.
outbox: list[OutgoingEmail] = []


def _build_message(email: str, purpose: str, code: str, display_name: str) -> OutgoingEmail:
    template = _TEMPLATES.get(purpose, _TEMPLATES["signup"])
    body = template["body"].format(
        name=display_name or "explorer",
        code=code,
        ttl_minutes=config.OTP_TTL_MINUTES,
    )
    return OutgoingEmail(
        to=email,
        purpose=purpose,
        subject=template["subject"],
        body=body,
        code=code,
    )


def _smtp_configured() -> bool:
    return bool(config.SMTP_HOST)


def _send_smtp(message: EmailMessage) -> None:
    with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=15) as server:
        if config.SMTP_STARTTLS:
            server.starttls()
        if config.SMTP_USER:
            server.login(config.SMTP_USER, config.SMTP_PASSWORD)
        server.send_message(message)


def queue_otp_email(
    background_tasks: BackgroundTasks,
    *,
    email: str,
    code: str,
    purpose: str,
    display_name: str = "",
) -> None:
    """Record the OTP email and schedule delivery (dev log or SMTP)."""
    outgoing = _build_message(email, purpose, code, display_name)
    outbox.append(outgoing)

    if config.AUTH_DEV_MODE or not _smtp_configured():
        # Dev/console delivery — the reference behaviour for local testing.
        logger.warning("[DEV OTP] %s (%s): %s", email, purpose, code)
        print(f"[DEV OTP] {email} ({purpose}): {code}", flush=True)
        return

    message = EmailMessage()
    message["From"] = config.SMTP_FROM
    message["To"] = email
    message["Subject"] = outgoing.subject
    message.set_content(outgoing.body)
    background_tasks.add_task(_send_smtp, message)
