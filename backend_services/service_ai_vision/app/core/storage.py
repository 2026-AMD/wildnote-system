# storage.py — luu anh scan vao thu muc uploads/ tra ve object_key
#
# Hien tai: luu dia chi ben trong service (demo/ nho quy mo).
# Khi len production: doi sang S3/ object storage — chi can thay module nay,
# cac noi goi save_image/get_path khong doi.

# Nạp thành phần cần dùng: uuid.
import uuid
# Nạp thành phần cần dùng: Path.
from pathlib import Path

# Gán giá trị cho UPLOAD_DIR.
UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads"

# Nhan dien dinh dang qua magic bytes (khong tin header do client gui)
_MAGIC_SIGNATURES: tuple[tuple[bytes, str], ...] = (
    (b"\xff\xd8\xff", "jpg"),
    (b"\x89PNG\r\n\x1a\n", "png"),
    (b"RIFF", "webp"),  # RIFF....WEBP
)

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
    # Trả kết quả cho nơi gọi hàm.
    return None


# Định nghĩa hàm save_image và các bước xử lý của hàm.
def save_image(data: bytes, fallback_ext: str = "png") -> str:
    """Luu bytes anh, tra ve object_key (ten file UUID, khong duong dan)."""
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
    # Gọi UPLOAD_DIR.mkdir để thực hiện bước xử lý.
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    # Gán giá trị cho object_key.
    object_key = f"{uuid.uuid4().hex}.{ext}"
    # Gọi (UPLOAD_DIR / object_key).write_bytes để thực hiện bước xử lý.
    (UPLOAD_DIR / object_key).write_bytes(data)
    # Trả kết quả cho nơi gọi hàm.
    return object_key


# Định nghĩa hàm get_path và các bước xử lý của hàm.
def get_path(object_key: str) -> Path:
    """Tra ve duong dan file; chan path traversal."""
    # Gán giá trị cho candidate.
    candidate = (UPLOAD_DIR / object_key).resolve()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if candidate.parent != UPLOAD_DIR.resolve():
        # Báo lỗi để nơi gọi xử lý.
        raise ValueError("object_key khong hop le")
    # Trả kết quả cho nơi gọi hàm.
    return candidate
