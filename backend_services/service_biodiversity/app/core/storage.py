# storage.py — luu/tra ve anh loai (biodiversity.species_media) tren dia cua dich vu.
#
# Hien tai: luu thu muc uploads/ ben trong service_biodiversity (demo/ nho quy mo).
# Khi len production: doi sang S3/ object storage — chi can thay module nay,
# cac noi goi save_species_image/get_path/delete_object khong doi.
#
# Object key dang "species/{species_key}/{uuid}.{ext}" de de quan ly theo loai.

import re
import uuid
from pathlib import Path

UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads"

# Nhan dien dinh dang qua magic bytes (khong tin header do client gui)
_MAGIC_SIGNATURES: tuple[tuple[bytes, str], ...] = (
    (b"\xff\xd8\xff", "jpg"),
    (b"\x89PNG\r\n\x1a\n", "png"),
    (b"RIFF", "webp"),  # RIFF....WEBP
    (b"GIF8", "gif"),
)

MAX_IMAGE_BYTES = 10 * 1024 * 1024  # 10MB

# species_key va moi segment trong object_key chi duoc chua chu/so/dau . _ -
_SAFE_SEGMENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


class StorageError(ValueError):
    """Loi input khong hop le (anh rong/qua lon/sai dinh dang/object_key sai)."""


def sniff_extension(data: bytes) -> str | None:
    for magic, ext in _MAGIC_SIGNATURES:
        if data.startswith(magic):
            return ext
    return None


def _safe_segment(value: str, label: str) -> str:
    segment = (value or "").strip()
    if not _SAFE_SEGMENT.match(segment) or ".." in segment:
        raise StorageError(f"{label} khong hop le: {value!r}")
    return segment


def save_species_image(species_key: str, data: bytes) -> str:
    """Luu bytes anh cua 1 loai, tra ve object_key (duong dan tu UPLOAD_DIR)."""
    if not data:
        raise StorageError("Anh rong")
    if len(data) > MAX_IMAGE_BYTES:
        raise StorageError(f"Anh qua lon (toi da {MAX_IMAGE_BYTES // (1024 * 1024)}MB)")
    ext = sniff_extension(data)
    if ext is None:
        raise StorageError("Dinh dang anh khong ho tro (chi chap nhan jpg/png/webp/gif)")

    key = _safe_segment(species_key, "species_key")
    folder = UPLOAD_DIR / "species" / key
    folder.mkdir(parents=True, exist_ok=True)
    object_key = f"species/{key}/{uuid.uuid4().hex}.{ext}"
    (UPLOAD_DIR / object_key).write_bytes(data)
    return object_key


def get_path(object_key: str) -> Path:
    """Tra ve duong dan file; chan path traversal."""
    if not object_key or "\\" in object_key:
        raise StorageError(f"object_key khong hop le: {object_key!r}")
    for segment in object_key.split("/"):
        _safe_segment(segment, "object_key")
    candidate = (UPLOAD_DIR / object_key).resolve()
    if not candidate.is_relative_to(UPLOAD_DIR.resolve()):
        raise StorageError(f"object_key khong hop le: {object_key!r}")
    return candidate


def delete_object(object_key: str) -> bool:
    """Xoa file theo object_key. Tra ve True neu thuc su xoa duoc (khong huy le)."""
    try:
        path = get_path(object_key)
    except StorageError:
        return False
    if path.is_file():
        path.unlink()
        return True
    return False
