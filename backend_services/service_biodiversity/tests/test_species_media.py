# tests/test_species_media.py
# Test upload/luu/tra ve anh species — MOCK thu muc uploads (khong ghi DB that).

# Nạp thành phần cần dùng: asyncio.
import asyncio
# Nạp thành phần cần dùng: io.
import io
# Nạp thành phần cần dùng: sys.
import sys
# Nạp thành phần cần dùng: uuid.
import uuid
# Nạp thành phần cần dùng: datetime, timezone.
from datetime import datetime, timezone
# Nạp thành phần cần dùng: Path.
from pathlib import Path

# Nạp thành phần cần dùng: pytest.
import pytest
# Nạp thành phần cần dùng: HTTPException, UploadFile.
from fastapi import HTTPException, UploadFile
# Nạp thành phần cần dùng: TestClient.
from fastapi.testclient import TestClient
# Nạp thành phần cần dùng: Headers.
from starlette.datastructures import Headers

# Gọi sys.path.insert để thực hiện bước xử lý.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Nạp thành phần cần dùng: storage.
from app.core import storage  # noqa: E402
# Nạp thành phần cần dùng: app.
from app.main import app  # noqa: E402
# Nạp thành phần cần dùng: admin_mod, species.
from app.routes import admin_mod, species as species_mod  # noqa: E402
# Nạp thành phần cần dùng: media_public_url.
from app.routes.species import media_public_url  # noqa: E402

# Gán giá trị cho client.
client = TestClient(app)

# Gán giá trị cho PNG.
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 32
# Gán giá trị cho JPG.
JPG = b"\xff\xd8\xff" + b"0" * 32


# Định nghĩa lớp _Column để nhóm dữ liệu và hành vi liên quan.
class _Column:
    # Định nghĩa hàm __init__ và các bước xử lý của hàm.
    def __init__(self, name: str):
        # Gán giá trị cho self.name.
        self.name = name


# Định nghĩa lớp FakeDb để nhóm dữ liệu và hành vi liên quan.
class FakeDb:
    """Fake psycopg.connect: tung execute lay 1 buoc (columns, row) — khong can DB that.

    Su dung duoc ca `with psycopg.connect(...) as conn, conn.cursor() as cur`.
    """

    # Định nghĩa hàm __init__ và các bước xử lý của hàm.
    def __init__(self, *steps):
        # Gán giá trị cho self.steps.
        self.steps = list(steps)
        # Gán giá trị cho self.calls.
        self.calls: list[tuple[str, tuple]] = []
        # Gán giá trị cho self.description.
        self.description: list[_Column] = []
        # Gán giá trị cho self._row.
        self._row = None

    # Định nghĩa hàm connect và các bước xử lý của hàm.
    def connect(self, *args, **kwargs):
        # Trả kết quả cho nơi gọi hàm.
        return self

    # Định nghĩa hàm cursor và các bước xử lý của hàm.
    def cursor(self):
        # Trả kết quả cho nơi gọi hàm.
        return self

    # Định nghĩa hàm __enter__ và các bước xử lý của hàm.
    def __enter__(self):
        # Trả kết quả cho nơi gọi hàm.
        return self

    # Định nghĩa hàm __exit__ và các bước xử lý của hàm.
    def __exit__(self, *exc):
        # Trả kết quả cho nơi gọi hàm.
        return False

    # Định nghĩa hàm execute và các bước xử lý của hàm.
    def execute(self, sql, params=None):
        # Gọi self.calls.append để thực hiện bước xử lý.
        self.calls.append((sql, params))
        # Gán giá trị cho (columns, payload).
        columns, payload = self.steps.pop(0)
        # Gán giá trị cho self._row.
        self._row = payload(params) if callable(payload) else payload
        # Gán giá trị cho self.description.
        self.description = [_Column(name) for name in columns]

    # Định nghĩa hàm fetchone và các bước xử lý của hàm.
    def fetchone(self):
        # Trả kết quả cho nơi gọi hàm.
        return self._row

    # Định nghĩa hàm fetchall và các bước xử lý của hàm.
    def fetchall(self):
        # Trả kết quả cho nơi gọi hàm.
        return [] if self._row is None else [self._row]


# Định nghĩa hàm _upload và các bước xử lý của hàm.
def _upload(filename: str, data: bytes, content_type: str) -> UploadFile:
    # Trả kết quả cho nơi gọi hàm.
    return UploadFile(file=io.BytesIO(data), filename=filename, headers=Headers({"content-type": content_type}))


@pytest.fixture()
def uploads(tmp_path, monkeypatch):
    """Chuyen UPLOAD_DIR vao tmp de test khong lam ban thu muc cua dich vu."""
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(storage, "UPLOAD_DIR", tmp_path)
    # Trả kết quả cho nơi gọi hàm.
    return tmp_path


# Định nghĩa hàm test_save_species_image_creates_object_key và các bước xử lý của hàm.
def test_save_species_image_creates_object_key(uploads):
    # Gán giá trị cho object_key.
    object_key = storage.save_species_image("crepe_myrtle", PNG)

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert object_key.startswith("species/crepe_myrtle/")
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert object_key.endswith(".png")
    # Gán giá trị cho path.
    path = storage.get_path(object_key)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert path.is_file() and path.read_bytes() == PNG


# Định nghĩa hàm test_save_species_image_sniffs_real_type và các bước xử lý của hàm.
def test_save_species_image_sniffs_real_type(uploads):
    # Header jpg chu khong phai ten file -> phai ra .jpg
    assert storage.save_species_image("rose", JPG).endswith(".jpg")


# Định nghĩa hàm test_save_rejects_unknown_format và các bước xử lý của hàm.
def test_save_rejects_unknown_format(uploads):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with pytest.raises(storage.StorageError):
        # Gọi storage.save_species_image để thực hiện bước xử lý.
        storage.save_species_image("rose", b"<html>khong phai anh</html>")


# Định nghĩa hàm test_save_rejects_empty_and_bad_key và các bước xử lý của hàm.
def test_save_rejects_empty_and_bad_key(uploads):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with pytest.raises(storage.StorageError):
        # Gọi storage.save_species_image để thực hiện bước xử lý.
        storage.save_species_image("rose", b"")
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with pytest.raises(storage.StorageError):
        # Gọi storage.save_species_image để thực hiện bước xử lý.
        storage.save_species_image("../etc", PNG)


# Định nghĩa hàm test_get_path_blocks_traversal và các bước xử lý của hàm.
def test_get_path_blocks_traversal(uploads):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with pytest.raises(storage.StorageError):
        # Gọi storage.get_path để thực hiện bước xử lý.
        storage.get_path("../secret.png")
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with pytest.raises(storage.StorageError):
        # Gọi storage.get_path để thực hiện bước xử lý.
        storage.get_path("species/../../secret.png")
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with pytest.raises(storage.StorageError):
        # Gọi storage.get_path để thực hiện bước xử lý.
        storage.get_path("")


# Định nghĩa hàm test_delete_object và các bước xử lý của hàm.
def test_delete_object(uploads):
    # Gán giá trị cho object_key.
    object_key = storage.save_species_image("rose", PNG)

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert storage.delete_object(object_key) is True
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert storage.get_path(object_key).is_file() is False
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert storage.delete_object(object_key) is False  # da xoa roi
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert storage.delete_object("../x.png") is False  # key sai -> khong huy le


# Định nghĩa hàm test_media_public_url_is_gateway_relative và các bước xử lý của hàm.
def test_media_public_url_is_gateway_relative():
    # Client/admin chi can noi API_BASE (gateway) truoc URL nay
    url = media_public_url("crepe_myrtle", "11111111-2222-3333-4444-555555555555")
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert url == "/species/crepe_myrtle/media/11111111-2222-3333-4444-555555555555"


# --- Handler: upload anh loai (fake DB, khong can Postgres that)


# Định nghĩa hàm _fake_db và các bước xử lý của hàm.
def _fake_db(monkeypatch, module, tmp_path=None):
    """Gan fake psycopg.connect (+ UPLOAD_DIR vao tmp neu truyen vao) cho module route."""
    # Gán giá trị cho fake.
    fake = FakeDb()
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(module, "get_dsn", lambda: "postgresql://fake")
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(module.psycopg, "connect", fake.connect)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if tmp_path is not None:
        # Gọi monkeypatch.setattr để thực hiện bước xử lý.
        monkeypatch.setattr(storage, "UPLOAD_DIR", tmp_path)
    # Trả kết quả cho nơi gọi hàm.
    return fake


# Định nghĩa hàm test_upload_species_media_success và các bước xử lý của hàm.
def test_upload_species_media_success(tmp_path, monkeypatch):
    # Gán giá trị cho media_id.
    media_id = str(uuid.uuid4())
    # 1) SELECT species -> co loai, 2) INSERT ... RETURNING (row lay object_key tu params)
    fake = FakeDb(
        (["species_key"], ("rose",)),
        (
            ["id", "object_key", "alt_text", "photographer", "license_name", "created_at"],
            lambda params: (media_id, params[1], None, None, None, datetime.now(timezone.utc)),
        ),
    )
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(admin_mod, "get_dsn", lambda: "postgresql://fake")
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(admin_mod.psycopg, "connect", fake.connect)
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(storage, "UPLOAD_DIR", tmp_path)

    # Gán giá trị cho record.
    record = asyncio.run(
        admin_mod.upload_species_media("rose", _upload("rose.png", PNG, "image/png"), None, None, None)
    )

    # imageUrl luon duong dan gateway-relative, dung media_id vua tra ve
    assert record["imageUrl"] == f"/species/rose/media/{media_id}"
    # File da duoc ghi dung object_key ma INSERT gui di
    insert_params = fake.calls[1][1]
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "biodiversity.species_media" in fake.calls[1][0]
    # Gán giá trị cho stored.
    stored = tmp_path / insert_params[1]
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert stored.is_file() and stored.read_bytes() == PNG
    # species_key khong bi path traversal
    assert "species/rose/" in insert_params[1] and ".." not in insert_params[1]


# Định nghĩa hàm test_upload_species_media_rejects_non_image và các bước xử lý của hàm.
def test_upload_species_media_rejects_non_image(tmp_path, monkeypatch):
    # Gọi _fake_db để thực hiện bước xử lý.
    _fake_db(monkeypatch, admin_mod, tmp_path)  # storage loi truoc khi cham vao DB

    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with pytest.raises(HTTPException) as exc:
        # Gọi asyncio.run để thực hiện bước xử lý.
        asyncio.run(
            admin_mod.upload_species_media("rose", _upload("evil.exe", b"MZ\x90\x00", "image/png"), None, None, None)
        )

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert exc.value.status_code == 422
    # Khong ruot file loi vao thu muc upload
    assert not (tmp_path / "species" / "rose").exists()


# --- Handler: public media endpoint (fake DB + file)


# Định nghĩa hàm test_serve_species_media_ok và các bước xử lý của hàm.
def test_serve_species_media_ok(tmp_path, monkeypatch):
    # Gán giá trị cho media_id.
    media_id = str(uuid.uuid4())
    # Gán giá trị cho object_key.
    object_key = f"species/rose/{media_id}.png"
    # Gán giá trị cho stored.
    stored = tmp_path / object_key
    # Gọi stored.parent.mkdir để thực hiện bước xử lý.
    stored.parent.mkdir(parents=True, exist_ok=True)
    # Gọi stored.write_bytes để thực hiện bước xử lý.
    stored.write_bytes(PNG)

    # Gán giá trị cho fake.
    fake = FakeDb((["object_key"], (object_key,)))
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(species_mod, "get_dsn", lambda: "postgresql://fake")
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(species_mod.psycopg, "connect", fake.connect)
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(storage, "UPLOAD_DIR", tmp_path)

    # Gán giá trị cho response.
    response = client.get(f"/species/rose/media/{media_id}")

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.content == PNG
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.headers["content-type"].startswith("image/png")
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "public" in response.headers["cache-control"]


# Định nghĩa hàm test_serve_species_media_missing và các bước xử lý của hàm.
def test_serve_species_media_missing(tmp_path, monkeypatch):
    # Gán giá trị cho fake.
    fake = FakeDb((["object_key"], None))  # DB tra ve 0 dong -> 404
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(species_mod, "get_dsn", lambda: "postgresql://fake")
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(species_mod.psycopg, "connect", fake.connect)
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(storage, "UPLOAD_DIR", tmp_path)

    # Gán giá trị cho response.
    response = client.get(f"/species/rose/media/{uuid.uuid4()}")

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 404


# Định nghĩa hàm test_serve_species_media_file_absent và các bước xử lý của hàm.
def test_serve_species_media_file_absent(tmp_path, monkeypatch):
    # Gán giá trị cho media_id.
    media_id = str(uuid.uuid4())
    # Gán giá trị cho fake.
    fake = FakeDb((["object_key"], (f"species/rose/{media_id}.png",)))
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(species_mod, "get_dsn", lambda: "postgresql://fake")
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(species_mod.psycopg, "connect", fake.connect)
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(storage, "UPLOAD_DIR", tmp_path)  # DB co row nhung file bi xoa

    # Gán giá trị cho response.
    response = client.get(f"/species/rose/media/{media_id}")

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 404
