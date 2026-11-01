# storage.py — luu anh scan vao thu muc uploads/ tra ve object_key
#
# Hien tai: luu dia chi ben trong service (demo/ nho quy mo).
# Khi len production: doi sang S3/ object storage — chi can thay module nay,
# cac noi goi save_image/get_path khong doi.

import uuid
from pathlib import Path

UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads"

# Nhan dien dinh dang qua magic bytes (khong tin header do client gui)
_MAGIC_SIGNATURES: tuple[tuple[bytes, str], ...] = (
    (b"\xff\xd8\xff", "jpg"),
    (b"\x89PNG\r\n\x1a\n", "png"),
    (b"RIFF", "webp"),  # RIFF....WEBP
)

MAX_IMAGE_BYTES = 10 * 1024 * 1024  # 10MB


def sniff_extension(data: bytes) -> str | None:
    for magic, ext in _MAGIC_SIGNATURES:
        if data.startswith(magic):
            return ext
    return None


def save_image(data: bytes, fallback_ext: str = "png") -> str:
    """Luu bytes anh, tra ve object_key (ten file UUID, khong duong dan)."""
    if not data:
        raise ValueError("Anh rong")
    if len(data) > MAX_IMAGE_BYTES:
        raise ValueError(f"Anh qua lon (toi da {MAX_IMAGE_BYTES // (1024 * 1024)}MB)")
    ext = sniff_extension(data) or fallback_ext
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    object_key = f"{uuid.uuid4().hex}.{ext}"
    (UPLOAD_DIR / object_key).write_bytes(data)
    return object_key


def get_path(object_key: str) -> Path:
    """Tra ve duong dan file; chan path traversal."""
    candidate = (UPLOAD_DIR / object_key).resolve()
    if candidate.parent != UPLOAD_DIR.resolve():
        raise ValueError("object_key khong hop le")
    return candidate
