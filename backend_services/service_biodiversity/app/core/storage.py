# storage.py — kiem tra dinh dang, giai ma Base64 va tao object_key cho anh luu trong PostgreSQL.

# Nạp thành phần cần dùng: base64.
import base64
# Nạp thành phần cần dùng: binascii.
import binascii
# Nạp thành phần cần dùng: re.
import re
# Nạp thành phần cần dùng: uuid.
import uuid

# Gán giá trị cho MAX_IMAGE_BYTES.
MAX_IMAGE_BYTES = 10 * 1024 * 1024  # 10MB

# Mapping phan mo rong sang MIME type de luu vao PostgreSQL.
EXT_TO_MIME: dict[str, str] = {
    "jpg": "image/jpeg",
    "png": "image/png",
    "webp": "image/webp",
    "gif": "image/gif",
}

# species_key va moi segment trong object_key chi duoc chua chu/so/dau . _ -
_SAFE_SEGMENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


# Định nghĩa lớp StorageError để nhóm dữ liệu và hành vi liên quan.
class StorageError(ValueError):
    """Loi input khong hop le (anh rong/qua lon/sai dinh dang/object_key sai)."""


# Định nghĩa hàm sniff_extension và các bước xử lý của hàm.
def sniff_extension(data: bytes) -> str | None:
    """Nhan dien dinh dang qua magic bytes (khong tin header do client gui)."""
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    return None


# Định nghĩa hàm _safe_segment và các bước xử lý của hàm.
def _safe_segment(value: str, label: str) -> str:
    # Gán giá trị cho segment.
    segment = (value or "").strip()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not _SAFE_SEGMENT.match(segment) or ".." in segment:
        # Báo lỗi để nơi gọi xử lý.
        raise StorageError(f"{label} khong hop le: {value!r}")
    # Trả kết quả cho nơi gọi hàm.
    return segment


# Định nghĩa hàm validate_image_bytes và các bước xử lý của hàm.
def validate_image_bytes(data: bytes) -> tuple[str, str]:
    """Kiem tra kich thuoc va dinh dang anh, tra ve (ext, mime_type)."""
    if not data:
        raise StorageError("Anh rong")
    if len(data) > MAX_IMAGE_BYTES:
        raise StorageError(f"Anh qua lon (toi da {MAX_IMAGE_BYTES // (1024 * 1024)}MB)")
    ext = sniff_extension(data)
    if ext is None:
        raise StorageError("Dinh dang anh khong ho tro (chi chap nhan jpg/png/webp/gif)")
    return ext, EXT_TO_MIME[ext]


# Định nghĩa hàm build_species_object_key và các bước xử lý của hàm.
def build_species_object_key(species_key: str, ext: str) -> str:
    """Tao object_key dinh danh cho anh loai luu trong DB."""
    key = _safe_segment(species_key, "species_key")
    return f"species/{key}/{uuid.uuid4().hex}.{ext}"


# Định nghĩa hàm build_observation_object_key và các bước xử lý của hàm.
def build_observation_object_key(observation_id: str, ext: str) -> str:
    """Tao object_key dinh danh cho anh observation luu trong DB."""
    key = _safe_segment(observation_id, "observation_id")
    return f"observations/{key}/{uuid.uuid4().hex}.{ext}"


# Định nghĩa hàm decode_base64_image và các bước xử lý của hàm.
def decode_base64_image(raw: str | None) -> bytes | None:
    """Giai ma chuoi Base64 (co the kem prefix data:image/...;base64,) thanh bytes."""
    if not raw or not raw.strip():
        return None
    cleaned = raw.strip()
    if "," in cleaned and cleaned.lower().startswith("data:"):
        cleaned = cleaned.split(",", 1)[1]
    cleaned = "".join(cleaned.split())
    try:
        return base64.b64decode(cleaned, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise StorageError("Du lieu anh Base64 khong hop le") from exc
