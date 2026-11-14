# Microservice Module: email_sender.py
"""OTP email delivery (mind-map: Register & Verify OTP → core/email_sender.py).

``AUTH_DEV_MODE=1`` explicitly enables console-only OTP delivery for local
testing. With dev mode off, valid SMTP settings are required and messages are
sent through the configured provider in a background task.
"""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: logging.
import logging
# Nạp thành phần cần dùng: smtplib.
import smtplib
# Nạp thành phần cần dùng: dataclass.
from dataclasses import dataclass
# Nạp thành phần cần dùng: EmailMessage.
from email.message import EmailMessage

# Nạp thành phần cần dùng: BackgroundTasks.
from fastapi import BackgroundTasks

# Nạp thành phần cần dùng: config.
from app import config

# Gán giá trị cho logger.
logger = logging.getLogger("wildnote.auth.email_sender")

# Gán giá trị cho _TEMPLATES.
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
    "delete": {
        "subject": "Confirm deletion of your Wildnote account",
        "body": (
            "Hi {name},\n\n"
            "Use this code to permanently delete your Wildnote account: {code}\n\n"
            "It expires in {ttl_minutes} minutes. If you did not request "
            "account deletion, change your password and contact support.\n\n"
            "— The Wildnote team"
        ),
    },
}


@dataclass
class OutgoingEmail:
    # Gán giá trị cho to.
    to: str
    # Gán giá trị cho purpose.
    purpose: str
    # Gán giá trị cho subject.
    subject: str
    # Gán giá trị cho body.
    body: str
    # Gán giá trị cho code.
    code: str


# In-memory log of generated OTP emails — handy in dev and used by the
# test-suite to read the code without a real mailbox.
outbox: list[OutgoingEmail] = []


# Định nghĩa hàm _build_message và các bước xử lý của hàm.
def _build_message(email: str, purpose: str, code: str, display_name: str) -> OutgoingEmail:
    # Gán giá trị cho template.
    template = _TEMPLATES.get(purpose, _TEMPLATES["signup"])
    # Gán giá trị cho body.
    body = template["body"].format(
        name=display_name or "explorer",
        code=code,
        ttl_minutes=config.OTP_TTL_MINUTES,
    )
    # Trả kết quả cho nơi gọi hàm.
    return OutgoingEmail(
        to=email,
        purpose=purpose,
        subject=template["subject"],
        body=body,
        code=code,
    )


# Định nghĩa hàm _smtp_configured và các bước xử lý của hàm.
def _smtp_configured() -> bool:
    # Trả kết quả cho nơi gọi hàm.
    return bool(
        config.SMTP_HOST.strip()
        and config.SMTP_USER.strip()
        and config.SMTP_PASSWORD.strip()
        and not config.SMTP_USER.strip().lower().startswith("your-")
        and not config.SMTP_PASSWORD.strip().lower().startswith("your-")
    )


# Định nghĩa hàm _send_smtp và các bước xử lý của hàm.
def _send_smtp(message: EmailMessage) -> None:
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=15) as server:
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if config.SMTP_STARTTLS:
            # Gọi server.starttls để thực hiện bước xử lý.
            server.starttls()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if config.SMTP_USER:
            # Gọi server.login để thực hiện bước xử lý.
            server.login(config.SMTP_USER, "".join(config.SMTP_PASSWORD.split()))
        # Gọi server.send_message để thực hiện bước xử lý.
        server.send_message(message)


# Định nghĩa hàm queue_otp_email và các bước xử lý của hàm.
def queue_otp_email(
    background_tasks: BackgroundTasks,
    *,
    email: str,
    code: str,
    purpose: str,
    display_name: str = "",
) -> None:
    """Record the OTP email and schedule delivery (dev log or SMTP)."""
    # Gán giá trị cho outgoing.
    outgoing = _build_message(email, purpose, code, display_name)

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if config.AUTH_DEV_MODE:
        # Gọi outbox.append để thực hiện bước xử lý.
        outbox.append(outgoing)
        # Dev/console delivery — the reference behaviour for local testing.
        logger.warning("[DEV OTP] %s (%s): %s", email, purpose, code)
        # Gọi print để thực hiện bước xử lý.
        print(f"[DEV OTP] {email} ({purpose}): {code}", flush=True)
        # Trả kết quả cho nơi gọi hàm.
        return

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not _smtp_configured():
        # Báo lỗi để nơi gọi xử lý.
        raise RuntimeError(
            "OTP email is enabled but SMTP is not configured. Set SMTP_HOST, "
            "SMTP_USER, and SMTP_PASSWORD, or explicitly enable AUTH_DEV_MODE."
        )

    # Gán giá trị cho message.
    message = EmailMessage()
    # Gán giá trị cho message['From'].
    message["From"] = config.SMTP_FROM or f"Wildnote <{config.SMTP_USER}>"
    # Gán giá trị cho message['To'].
    message["To"] = email
    # Gán giá trị cho message['Subject'].
    message["Subject"] = outgoing.subject
    # Gọi message.set_content để thực hiện bước xử lý.
    message.set_content(outgoing.body)
    # Gọi background_tasks.add_task để thực hiện bước xử lý.
    background_tasks.add_task(_send_smtp, message)
