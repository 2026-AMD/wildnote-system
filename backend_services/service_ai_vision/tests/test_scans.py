# tests/test_scans.py
# Test GET /scans — MOCK data-access, khong doc/ ghi database that.

import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import app  # noqa: E402
from app.routes import scans as m  # noqa: E402

client = TestClient(app)

NOW = datetime(2026, 10, 21, 8, 0, tzinfo=timezone.utc)

FAKE_ROWS = [
    {
        "id": uuid.uuid4(),
        "user_id": uuid.uuid4(),
        "image_object_key": "abc123.png",
        "status": "completed",
        "model_version": "vit_b_16",
        "selected_species_key": "crepe_myrtle",
        "match_score": 0.91,
        "created_at": NOW,
        "completed_at": NOW,
    },
    {
        "id": uuid.uuid4(),
        "user_id": None,
        "image_object_key": "def456.jpg",
        "status": "no_match",
        "model_version": "vit_b_16",
        "selected_species_key": None,
        "match_score": 0.31,
        "created_at": NOW,
        "completed_at": NOW,
    },
]


def test_list_scans_success(monkeypatch):
    monkeypatch.setattr(m, "fetch_scans", lambda user_id, limit, offset: list(FAKE_ROWS))
    monkeypatch.setattr(m, "fetch_scan_count", lambda user_id: 2)

    resp = client.get("/scans")

    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 2
    assert len(body["items"]) == 2
    item = body["items"][0]
    # UUID/ datetime da duoc convert sang JSON
    assert isinstance(item["id"], str)
    assert isinstance(item["created_at"], str)
    assert item["selected_species_key"] == "crepe_myrtle"
    # khong truong thong tin nhay cam
    assert "password" not in str(body).lower()


def test_list_scans_filter_by_user(monkeypatch):
    seen = {}

    def fake_fetch(user_id, limit, offset):
        seen["user_id"] = user_id
        return []

    monkeypatch.setattr(m, "fetch_scans", fake_fetch)
    monkeypatch.setattr(m, "fetch_scan_count", lambda user_id: 0)

    uid = uuid.uuid4()
    resp = client.get(f"/scans?user_id={uid}&limit=5&offset=10")

    assert resp.status_code == 200
    assert seen["user_id"] == uid
    assert resp.json()["limit"] == 5
    assert resp.json()["offset"] == 10


def test_list_scans_invalid_params():
    assert client.get("/scans?limit=0").status_code == 422  # ge=1
    assert client.get("/scans?offset=-1").status_code == 422  # ge=0
    assert client.get("/scans?user_id=khong-phai-uuid").status_code == 422


def test_list_scans_db_error(monkeypatch):
    def boom(user_id, limit, offset):
        raise psycopg.Error("ket noi that bai")

    monkeypatch.setattr(m, "fetch_scans", boom)
    monkeypatch.setattr(m, "fetch_scan_count", lambda user_id: 0)

    resp = client.get("/scans")
    assert resp.status_code == 500
    assert "DB_LOI" in resp.json()["detail"]


# ---------- POST /scans/{id}/confirm ----------

def test_scan_confirm_success(monkeypatch):
    monkeypatch.setattr(m, "species_exists", lambda key: True)
    monkeypatch.setattr(
        m,
        "confirm_scan",
        lambda sid, uid, key: {
            "id": sid,
            "user_id": uid,
            "selected_species_key": key,
            "status": "completed",
            "completed_at": NOW.replace(hour=9),
        },
    )

    sid = uuid.uuid4()
    uid = uuid.uuid4()
    resp = client.post(
        f"/scans/{sid}/confirm",
        json={"user_id": str(uid), "species_key": "crepe_myrtle"},
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "completed"
    assert body["selected_species_key"] == "crepe_myrtle"
    assert isinstance(body["id"], str)


def test_scan_confirm_species_not_found(monkeypatch):
    monkeypatch.setattr(m, "species_exists", lambda key: False)

    resp = client.post(
        f"/scans/{uuid.uuid4()}/confirm",
        json={"user_id": str(uuid.uuid4()), "species_key": "khong_co"},
    )
    assert resp.status_code == 404
    assert resp.json()["detail"] == "LOAI_KHONG_TON_TAI"


def test_scan_confirm_not_owner_404(monkeypatch):
    monkeypatch.setattr(m, "species_exists", lambda key: True)
    monkeypatch.setattr(m, "confirm_scan", lambda sid, uid, key: None)

    resp = client.post(
        f"/scans/{uuid.uuid4()}/confirm",
        json={"user_id": str(uuid.uuid4()), "species_key": "crepe_myrtle"},
    )
    assert resp.status_code == 404
    assert "SCAN_KHONG_TON_TAI_HOAC_KHONG_PHAI_CUA_BAN" in resp.json()["detail"]
