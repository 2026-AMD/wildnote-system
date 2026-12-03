# storage.py — kiem tra anh scan va tao object_key/mime_type luu truc tiep vao PostgreSQL.

# Nạp thành phần cần dùng: uuid.
import uuid

# Nhan dien dinh dang qua magic bytes (khong tin header do client gui)
_MAGIC_SIGNATURES: tuple[tuple[bytes, str], ...] = (
    (b"\xff\xd8\xff", "jpg"),
    (b"\x89PNG\r\n\x1a\n", "png"),
)

# Mapping phan mo rong sang MIME type de luu vao PostgreSQL.
EXT_TO_MIME: dict[str, str] = {
    "jpg": "image/jpeg",
    "png": "image/png",
    "webp": "image/webp",
    "gif": "image/gif",
}

# Gán giá trị cho MAX_IMAGE_BYTES.
MAX_IMAGE_BYTES = 10 * 1024 * 1024  # 10MB


# Định nghĩa hàm sniff_extension và các bước xử lý của hàm.
def sniff_extension(data: bytes) -> str | None:
    # Duyệt lần lượt các phần tử qua (magic, ext).
    for magic, ext in _MAGIC_SIGNATURES:
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if data.startswith(magic):
            # Trả kết quả cho nơi gọi hàm.
            return ext
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    # Trả kết quả cho nơi gọi hàm.
    return None


# Định nghĩa hàm prepare_scan_image và các bước xử lý của hàm.
def prepare_scan_image(data: bytes, fallback_ext: str = "png") -> tuple[str, str]:
    """Kiem tra kich thuoc/dinh dang anh, tra ve (object_key, mime_type) khong ghi ra disk."""
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not data:
        # Báo lỗi để nơi gọi xử lý.
        raise ValueError("Anh rong")
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if len(data) > MAX_IMAGE_BYTES:
        # Báo lỗi để nơi gọi xử lý.
        raise ValueError(f"Anh qua lon (toi da {MAX_IMAGE_BYTES // (1024 * 1024)}MB)")
    # Gán giá trị cho ext.
    ext = sniff_extension(data) or fallback_ext
    # Gán giá trị cho object_key.
    object_key = f"{uuid.uuid4().hex}.{ext}"
    # Trả kết quả cho nơi gọi hàm.
    return object_key, EXT_TO_MIME.get(ext, "image/png")
