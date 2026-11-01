# tests/test_identify_base64.py
# Test endpoint POST /identify/base64 — MOCK toan bo model/DB/ storage.
# Khong goi torch/ PIL that, KHONG ghi database that.

import base64
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import app  # noqa: E402
from app.routes import identify_base64 as m  # noqa: E402

client = TestClient(app)

# Bytes gia lap "anh" (chi can base64 hop le, vi the 8 byte la du)
FAKE_IMAGE_B64 = base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"\x00" * 8).decode()


def test_identify_base64_success(monkeypatch):
    monkeypatch.setattr(m, "get_vectors", lambda: [{"species_id": "x"}])
    monkeypatch.setattr(m, "open_pil_image", lambda data: object())
    monkeypatch.setattr(
        m,
        "match_image",
        lambda img, top_n=3: (
            "crepe_myrtle",
            0.91,
            [
                {"species_key": "crepe_myrtle", "similarity": 0.91},
                {"species_key": "orchid", "similarity": 0.55},
            ],
        ),
    )
    monkeypatch.setattr(m.storage, "save_image", lambda data, **kw: "fake.png")
    monkeypatch.setattr(
        m.scans_repo, "record_scan", lambda **kw: uuid.uuid4()
    )

    resp = client.post(
        "/identify/base64", json={"image_base64": FAKE_IMAGE_B64}
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["matched"] is True
    assert body["species_key"] == "crepe_myrtle"
    assert body["confidence"] == pytest.approx(0.91)
    assert len(body["predictions"]) == 2
    assert uuid.UUID(body["scan_id"])  # scan_id la UUID hop le


def test_identify_base64_low_confidence_not_matched(monkeypatch):
    monkeypatch.setattr(m, "get_vectors", lambda: [{"species_id": "x"}])
    monkeypatch.setattr(m, "open_pil_image", lambda data: object())
    monkeypatch.setattr(
        m,
        "match_image",
        lambda img, top_n=3: (
            "orchid",
            0.31,
            [{"species_key": "orchid", "similarity": 0.31}],
        ),
    )
    monkeypatch.setattr(m.storage, "save_image", lambda data, **kw: "fake.png")
    monkeypatch.setattr(
        m.scans_repo, "record_scan", lambda **kw: uuid.uuid4()
    )

    resp = client.post(
        "/identify/base64", json={"image_base64": FAKE_IMAGE_B64}
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["matched"] is False
    assert body["species_key"] is None
    # van luu lich su scan (status no_match) -> co scan_id tra ve
    assert body["scan_id"]


def test_identify_base64_invalid_base64():
    resp = client.post(
        "/identify/base64", json={"image_base64": "day-la-base64-sai!!!khongphai"}
    )
    assert resp.status_code == 400
    assert "IMAGE_INVALID" in resp.json()["detail"]


def test_identify_base64_db_failure_returns_500(monkeypatch):
    monkeypatch.setattr(m, "get_vectors", lambda: [{"species_id": "x"}])
    monkeypatch.setattr(m, "open_pil_image", lambda data: object())
    monkeypatch.setattr(
        m, "match_image", lambda img, top_n=3: ("orchid", 0.9, [])
    )
    monkeypatch.setattr(m.storage, "save_image", lambda data, **kw: "fake.png")

    def _boom(**kw):
        raise RuntimeError("DB ket noi that bai")

    monkeypatch.setattr(m.scans_repo, "record_scan", _boom)

    resp = client.post(
        "/identify/base64", json={"image_base64": FAKE_IMAGE_B64}
    )
    assert resp.status_code == 500
    assert "KHONG_LUU_DUOC_SCAN" in resp.json()["detail"]


def test_decode_base64_accepts_data_uri_prefix():
    data_uri = "data:image/png;base64," + FAKE_IMAGE_B64
    decoded = m.decode_base64_image(data_uri)
    assert decoded.startswith(b"\x89PNG")


def test_decode_base64_rejects_empty():
    with pytest.raises(ValueError):
        m.decode_base64_image("")
