# tests/test_species_media.py
# Test upload/luu/tra ve anh species — MOCK thu muc uploads (khong ghi DB that).

import asyncio
import io
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi import HTTPException, UploadFile
from fastapi.testclient import TestClient
from starlette.datastructures import Headers

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core import storage  # noqa: E402
from app.main import app  # noqa: E402
from app.routes import admin_mod, species as species_mod  # noqa: E402
from app.routes.species import media_public_url  # noqa: E402

client = TestClient(app)

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 32
JPG = b"\xff\xd8\xff" + b"0" * 32


class _Column:
    def __init__(self, name: str):
        self.name = name


class FakeDb:
    """Fake psycopg.connect: tung execute lay 1 buoc (columns, row) — khong can DB that.

    Su dung duoc ca `with psycopg.connect(...) as conn, conn.cursor() as cur`.
    """

    def __init__(self, *steps):
        self.steps = list(steps)
        self.calls: list[tuple[str, tuple]] = []
        self.description: list[_Column] = []
        self._row = None

    def connect(self, *args, **kwargs):
        return self

    def cursor(self):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params=None):
        self.calls.append((sql, params))
        columns, payload = self.steps.pop(0)
        self._row = payload(params) if callable(payload) else payload
        self.description = [_Column(name) for name in columns]

    def fetchone(self):
        return self._row

    def fetchall(self):
        return [] if self._row is None else [self._row]


def _upload(filename: str, data: bytes, content_type: str) -> UploadFile:
    return UploadFile(file=io.BytesIO(data), filename=filename, headers=Headers({"content-type": content_type}))


@pytest.fixture()
def uploads(tmp_path, monkeypatch):
    """Chuyen UPLOAD_DIR vao tmp de test khong lam ban thu muc cua dich vu."""
    monkeypatch.setattr(storage, "UPLOAD_DIR", tmp_path)
    return tmp_path


def test_save_species_image_creates_object_key(uploads):
    object_key = storage.save_species_image("crepe_myrtle", PNG)

    assert object_key.startswith("species/crepe_myrtle/")
    assert object_key.endswith(".png")
    path = storage.get_path(object_key)
    assert path.is_file() and path.read_bytes() == PNG


def test_save_species_image_sniffs_real_type(uploads):
    # Header jpg chu khong phai ten file -> phai ra .jpg
    assert storage.save_species_image("rose", JPG).endswith(".jpg")


def test_save_rejects_unknown_format(uploads):
    with pytest.raises(storage.StorageError):
        storage.save_species_image("rose", b"<html>khong phai anh</html>")


def test_save_rejects_empty_and_bad_key(uploads):
    with pytest.raises(storage.StorageError):
        storage.save_species_image("rose", b"")
    with pytest.raises(storage.StorageError):
        storage.save_species_image("../etc", PNG)


def test_get_path_blocks_traversal(uploads):
    with pytest.raises(storage.StorageError):
        storage.get_path("../secret.png")
    with pytest.raises(storage.StorageError):
        storage.get_path("species/../../secret.png")
    with pytest.raises(storage.StorageError):
        storage.get_path("")


def test_delete_object(uploads):
    object_key = storage.save_species_image("rose", PNG)

    assert storage.delete_object(object_key) is True
    assert storage.get_path(object_key).is_file() is False
    assert storage.delete_object(object_key) is False  # da xoa roi
    assert storage.delete_object("../x.png") is False  # key sai -> khong huy le


def test_media_public_url_is_gateway_relative():
    # Client/admin chi can noi API_BASE (gateway) truoc URL nay
    url = media_public_url("crepe_myrtle", "11111111-2222-3333-4444-555555555555")
    assert url == "/species/crepe_myrtle/media/11111111-2222-3333-4444-555555555555"


# --- Handler: upload anh loai (fake DB, khong can Postgres that)


def _fake_db(monkeypatch, module, tmp_path=None):
    """Gan fake psycopg.connect (+ UPLOAD_DIR vao tmp neu truyen vao) cho module route."""
    fake = FakeDb()
    monkeypatch.setattr(module, "get_dsn", lambda: "postgresql://fake")
    monkeypatch.setattr(module.psycopg, "connect", fake.connect)
    if tmp_path is not None:
        monkeypatch.setattr(storage, "UPLOAD_DIR", tmp_path)
    return fake


def test_upload_species_media_success(tmp_path, monkeypatch):
    media_id = str(uuid.uuid4())
    # 1) SELECT species -> co loai, 2) INSERT ... RETURNING (row lay object_key tu params)
    fake = FakeDb(
        (["species_key"], ("rose",)),
        (
            ["id", "object_key", "alt_text", "photographer", "license_name", "created_at"],
            lambda params: (media_id, params[1], None, None, None, datetime.now(timezone.utc)),
        ),
    )
    monkeypatch.setattr(admin_mod, "get_dsn", lambda: "postgresql://fake")
    monkeypatch.setattr(admin_mod.psycopg, "connect", fake.connect)
    monkeypatch.setattr(storage, "UPLOAD_DIR", tmp_path)

    record = asyncio.run(
        admin_mod.upload_species_media("rose", _upload("rose.png", PNG, "image/png"), None, None, None)
    )

    # imageUrl luon duong dan gateway-relative, dung media_id vua tra ve
    assert record["imageUrl"] == f"/species/rose/media/{media_id}"
    # File da duoc ghi dung object_key ma INSERT gui di
    insert_params = fake.calls[1][1]
    assert "biodiversity.species_media" in fake.calls[1][0]
    stored = tmp_path / insert_params[1]
    assert stored.is_file() and stored.read_bytes() == PNG
    # species_key khong bi path traversal
    assert "species/rose/" in insert_params[1] and ".." not in insert_params[1]


def test_upload_species_media_rejects_non_image(tmp_path, monkeypatch):
    _fake_db(monkeypatch, admin_mod, tmp_path)  # storage loi truoc khi cham vao DB

    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            admin_mod.upload_species_media("rose", _upload("evil.exe", b"MZ\x90\x00", "image/png"), None, None, None)
        )

    assert exc.value.status_code == 422
    # Khong ruot file loi vao thu muc upload
    assert not (tmp_path / "species" / "rose").exists()


# --- Handler: public media endpoint (fake DB + file)


def test_serve_species_media_ok(tmp_path, monkeypatch):
    media_id = str(uuid.uuid4())
    object_key = f"species/rose/{media_id}.png"
    stored = tmp_path / object_key
    stored.parent.mkdir(parents=True, exist_ok=True)
    stored.write_bytes(PNG)

    fake = FakeDb((["object_key"], (object_key,)))
    monkeypatch.setattr(species_mod, "get_dsn", lambda: "postgresql://fake")
    monkeypatch.setattr(species_mod.psycopg, "connect", fake.connect)
    monkeypatch.setattr(storage, "UPLOAD_DIR", tmp_path)

    response = client.get(f"/species/rose/media/{media_id}")

    assert response.status_code == 200
    assert response.content == PNG
    assert response.headers["content-type"].startswith("image/png")
    assert "public" in response.headers["cache-control"]


def test_serve_species_media_missing(tmp_path, monkeypatch):
    fake = FakeDb((["object_key"], None))  # DB tra ve 0 dong -> 404
    monkeypatch.setattr(species_mod, "get_dsn", lambda: "postgresql://fake")
    monkeypatch.setattr(species_mod.psycopg, "connect", fake.connect)
    monkeypatch.setattr(storage, "UPLOAD_DIR", tmp_path)

    response = client.get(f"/species/rose/media/{uuid.uuid4()}")

    assert response.status_code == 404


def test_serve_species_media_file_absent(tmp_path, monkeypatch):
    media_id = str(uuid.uuid4())
    fake = FakeDb((["object_key"], (f"species/rose/{media_id}.png",)))
    monkeypatch.setattr(species_mod, "get_dsn", lambda: "postgresql://fake")
    monkeypatch.setattr(species_mod.psycopg, "connect", fake.connect)
    monkeypatch.setattr(storage, "UPLOAD_DIR", tmp_path)  # DB co row nhung file bi xoa

    response = client.get(f"/species/rose/media/{media_id}")

    assert response.status_code == 404
