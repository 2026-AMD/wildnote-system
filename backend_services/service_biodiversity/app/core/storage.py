# storage.py — luu/tra ve anh loai (biodiversity.species_media) tren dia cua dich vu.
#
# Hien tai: luu thu muc uploads/ ben trong service_biodiversity (demo/ nho quy mo).
# Khi len production: doi sang S3/ object storage — chi can thay module nay,
# cac noi goi save_species_image/get_path/delete_object khong doi.
#
# Object key dang "species/{species_key}/{uuid}.{ext}" de de quan ly theo loai.

# Nạp thành phần cần dùng: re.
import re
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
    (b"GIF8", "gif"),
)

# Gán giá trị cho MAX_IMAGE_BYTES.
MAX_IMAGE_BYTES = 10 * 1024 * 1024  # 10MB

# species_key va moi segment trong object_key chi duoc chua chu/so/dau . _ -
_SAFE_SEGMENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


# Định nghĩa lớp StorageError để nhóm dữ liệu và hành vi liên quan.
class StorageError(ValueError):
    """Loi input khong hop le (anh rong/qua lon/sai dinh dang/object_key sai)."""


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


# Định nghĩa hàm save_species_image và các bước xử lý của hàm.
def save_species_image(species_key: str, data: bytes) -> str:
    """Luu bytes anh cua 1 loai, tra ve object_key (duong dan tu UPLOAD_DIR)."""
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not data:
        # Báo lỗi để nơi gọi xử lý.
        raise StorageError("Anh rong")
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if len(data) > MAX_IMAGE_BYTES:
        # Báo lỗi để nơi gọi xử lý.
        raise StorageError(f"Anh qua lon (toi da {MAX_IMAGE_BYTES // (1024 * 1024)}MB)")
    # Gán giá trị cho ext.
    ext = sniff_extension(data)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if ext is None:
        # Báo lỗi để nơi gọi xử lý.
        raise StorageError("Dinh dang anh khong ho tro (chi chap nhan jpg/png/webp/gif)")

    # Gán giá trị cho key.
    key = _safe_segment(species_key, "species_key")
    # Gán giá trị cho folder.
    folder = UPLOAD_DIR / "species" / key
    # Gọi folder.mkdir để thực hiện bước xử lý.
    folder.mkdir(parents=True, exist_ok=True)
    # Gán giá trị cho object_key.
    object_key = f"species/{key}/{uuid.uuid4().hex}.{ext}"
    # Gọi (UPLOAD_DIR / object_key).write_bytes để thực hiện bước xử lý.
    (UPLOAD_DIR / object_key).write_bytes(data)
    # Trả kết quả cho nơi gọi hàm.
    return object_key


# Định nghĩa hàm get_path và các bước xử lý của hàm.
def get_path(object_key: str) -> Path:
    """Tra ve duong dan file; chan path traversal."""
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not object_key or "\\" in object_key:
        # Báo lỗi để nơi gọi xử lý.
        raise StorageError(f"object_key khong hop le: {object_key!r}")
    # Duyệt lần lượt các phần tử qua segment.
    for segment in object_key.split("/"):
        # Gọi _safe_segment để thực hiện bước xử lý.
        _safe_segment(segment, "object_key")
    # Gán giá trị cho candidate.
    candidate = (UPLOAD_DIR / object_key).resolve()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not candidate.is_relative_to(UPLOAD_DIR.resolve()):
        # Báo lỗi để nơi gọi xử lý.
        raise StorageError(f"object_key khong hop le: {object_key!r}")
    # Trả kết quả cho nơi gọi hàm.
    return candidate


# Định nghĩa hàm delete_object và các bước xử lý của hàm.
def delete_object(object_key: str) -> bool:
    """Xoa file theo object_key. Tra ve True neu thuc su xoa duoc (khong huy le)."""
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho path.
        path = get_path(object_key)
    except StorageError:
        # Trả kết quả cho nơi gọi hàm.
        return False
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if path.is_file():
        # Gọi path.unlink để thực hiện bước xử lý.
        path.unlink()
        # Trả kết quả cho nơi gọi hàm.
        return True
    # Trả kết quả cho nơi gọi hàm.
    return False
