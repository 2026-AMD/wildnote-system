# tests/test_xp.py
# Test API XP/Level — MOCK data-access, khong doc/ ghi database that.

import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

import psycopg
from fastapi import HTTPException
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import app  # noqa: E402
from app.routes import xp as m  # noqa: E402

client = TestClient(app)

NOW = datetime(2026, 10, 22, 8, 0, tzinfo=timezone.utc)

LEVELS = [
    {"level": 1, "xp_required": 0, "badge_code": None},
    {"level": 2, "xp_required": 50, "badge_code": None},
    {"level": 3, "xp_required": 150, "badge_code": "level_3_badge"},
]


# ---------- POST /xp/award ----------

def test_award_scan_confirm_success(monkeypatch):
    monkeypatch.setattr(m, "validate_scan_confirm", lambda u, s: None)
    monkeypatch.setattr(
        m,
        "record_award",
        lambda u, r, st, sid, p: {
            "awarded_xp": 50,
            "already_awarded": False,
            "total_xp": 150,
            "level": 3,
            "leveled_up": True,
            "badges_awarded": ["level_3_badge"],
        },
    )

    resp = client.post(
        "/xp/award",
        json={
            "user_id": str(uuid.uuid4()),
            "reason": "scan_confirm",
            "source_id": str(uuid.uuid4()),
        },
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["awarded_xp"] == 50
    assert body["leveled_up"] is True
    assert body["badges_awarded"] == ["level_3_badge"]


def test_award_journal_save(monkeypatch):
    seen = {}

    monkeypatch.setattr(m, "validate_journal_source", lambda u, s: None)

    def fake_record(u, reason, stype, sid, points):
        seen.update(reason=reason, stype=stype, points=points)
        return {
            "awarded_xp": 50,
            "already_awarded": False,
            "total_xp": 50,
            "level": 2,
            "leveled_up": True,
            "badges_awarded": [],
        }

    monkeypatch.setattr(m, "record_award", fake_record)

    resp = client.post(
        "/xp/award",
        json={
            "user_id": str(uuid.uuid4()),
            "reason": "journal_save",
            "source_id": str(uuid.uuid4()),
        },
    )

    assert resp.status_code == 200
    assert seen["reason"] == "journal_save"
    assert seen["stype"] == "observation"
    assert seen["points"] == 50
    assert resp.json()["level"] == 2


def test_award_invalid_reason_422():
    resp = client.post(
        "/xp/award",
        json={
            "user_id": str(uuid.uuid4()),
            "reason": "hack_xp",
            "source_id": str(uuid.uuid4()),
        },
    )
    assert resp.status_code == 422  # Literal reject


def test_award_scan_not_confirmed_409(monkeypatch):
    def deny(u, s):
        raise HTTPException(status_code=409, detail="CHUA_XAC_NHAN_LOAI")

    monkeypatch.setattr(m, "validate_scan_confirm", deny)

    resp = client.post(
        "/xp/award",
        json={
            "user_id": str(uuid.uuid4()),
            "reason": "scan_confirm",
            "source_id": str(uuid.uuid4()),
        },
    )
    assert resp.status_code == 409
    assert resp.json()["detail"] == "CHUA_XAC_NHAN_LOAI"


def test_award_db_missing_patch_503(monkeypatch):
    monkeypatch.setattr(m, "validate_scan_confirm", lambda u, s: None)

    def boom(u, r, st, sid, p):
        raise psycopg.Error('relation "community.user_xp" does not exist')

    monkeypatch.setattr(m, "record_award", boom)

    resp = client.post(
        "/xp/award",
        json={
            "user_id": str(uuid.uuid4()),
            "reason": "scan_confirm",
            "source_id": str(uuid.uuid4()),
        },
    )
    assert resp.status_code == 503
    assert "03_xp_levels.sql" in resp.json()["detail"]


# ---------- POST /challenges/{id}/complete ----------

def test_challenge_complete_success(monkeypatch):
    monkeypatch.setattr(
        m,
        "complete_challenge_tx",
        lambda cid, uid: {
            "awarded_xp": 200,
            "already_awarded": False,
            "total_xp": 350,
            "level": 3,
            "leveled_up": False,
            "badges_awarded": ["challenge_badge"],
        },
    )

    resp = client.post(
        f"/challenges/{uuid.uuid4()}/complete",
        json={"user_id": str(uuid.uuid4())},
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["awarded_xp"] == 200
    assert body["badges_awarded"] == ["challenge_badge"]


def test_challenge_complete_not_joined_409(monkeypatch):
    def deny(cid, uid):
        raise HTTPException(status_code=409, detail="CHUA_THAM_GIA_THU_THACH")

    monkeypatch.setattr(m, "complete_challenge_tx", deny)

    resp = client.post(
        f"/challenges/{uuid.uuid4()}/complete",
        json={"user_id": str(uuid.uuid4())},
    )
    assert resp.status_code == 409


# ---------- GET /xp/{user_id} ----------

def test_xp_progress_mid_level(monkeypatch):
    monkeypatch.setattr(
        m,
        "fetch_user_xp",
        lambda uid: {"user_id": str(uid), "total_xp": 100, "level": 2},
    )
    monkeypatch.setattr(m, "fetch_levels", lambda: LEVELS)

    resp = client.get(f"/xp/{uuid.uuid4()}")

    assert resp.status_code == 200
    body = resp.json()
    assert body["total_xp"] == 100
    assert body["level"] == 2
    assert body["xp_this_level"] == 50   # 100 - nguong level 2 (50)
    assert body["xp_to_next_level"] == 50  # 150 - 100
    assert body["next_level"] == 3
    assert body["percent"] == 50.0


def test_xp_progress_new_user_defaults(monkeypatch):
    monkeypatch.setattr(
        m, "fetch_user_xp", lambda uid: {"user_id": str(uid), "total_xp": 0, "level": 1}
    )
    monkeypatch.setattr(m, "fetch_levels", lambda: LEVELS)

    resp = client.get(f"/xp/{uuid.uuid4()}")
    body = resp.json()
    assert body["level"] == 1
    assert body["xp_this_level"] == 0
    assert body["xp_to_next_level"] == 50


def test_xp_progress_max_level(monkeypatch):
    monkeypatch.setattr(
        m, "fetch_user_xp", lambda uid: {"user_id": str(uid), "total_xp": 150, "level": 3}
    )
    monkeypatch.setattr(m, "fetch_levels", lambda: LEVELS)

    resp = client.get(f"/xp/{uuid.uuid4()}")
    body = resp.json()
    assert body["next_level"] is None
    assert body["xp_to_next_level"] is None
    assert body["percent"] == 100.0


# ---------- GET /levels ----------

def test_list_levels(monkeypatch):
    monkeypatch.setattr(m, "fetch_levels", lambda: LEVELS)

    resp = client.get("/levels")

    assert resp.status_code == 200
    body = resp.json()
    assert body["count"] == 3
    assert body["items"][2]["badge_code"] == "level_3_badge"
