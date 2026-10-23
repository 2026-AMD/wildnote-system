# tests/test_community_reads.py
# Test leaderboard / events / challenges / badges — MOCK data-access.

import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import app  # noqa: E402
from app.routes import feed_events as fe  # noqa: E402
from app.routes import leaderboard as lb  # noqa: E402

client = TestClient(app)

NOW = datetime(2026, 11, 1, 7, 0, tzinfo=timezone.utc)


# ---------- Leaderboard ----------

def test_leaderboard_success(monkeypatch):
    monkeypatch.setattr(
        lb,
        "fetch_leaderboard",
        lambda limit: [
            {"user_id": uuid.uuid4(), "display_name": "Phuc", "total_xp": 500, "rank": 1},
            {"user_id": uuid.uuid4(), "display_name": "Thang", "total_xp": 300, "rank": 2},
        ],
    )

    resp = client.get("/leaderboard")

    assert resp.status_code == 200
    body = resp.json()
    assert body["count"] == 2
    top = body["items"][0]
    assert top["rank"] == 1
    assert top["total_xp"] == 500
    assert isinstance(top["user_id"], str)  # UUID -> str


def test_leaderboard_view_missing_returns_503(monkeypatch):
    def boom(limit):
        raise psycopg.Error(
            'relation "community.v_leaderboard_top" does not exist'
        )

    monkeypatch.setattr(lb, "fetch_leaderboard", boom)

    resp = client.get("/leaderboard")

    assert resp.status_code == 503
    detail = resp.json()["detail"]
    assert "VIEW_CHUA_TAO" in detail
    assert "02_postgis_patch.sql" in detail  # huong dan khac phuc ro rang


def test_leaderboard_invalid_limit():
    assert client.get("/leaderboard?limit=0").status_code == 422
    assert client.get("/leaderboard?limit=101").status_code == 422


# ---------- Events ----------

def test_events_success(monkeypatch):
    monkeypatch.setattr(
        fe,
        "fetch_events",
        lambda status, limit, offset: [
            {
                "id": uuid.uuid4(),
                "title": "Ngày hội bảo tồn",
                "description": "Tham gia ghi nhận loài",
                "starts_at": NOW,
                "ends_at": None,
                "location_label": "Công viên thủ đức",
                "status": "active",
                "participant_count": 12,
            }
        ],
    )

    resp = client.get("/events")

    assert resp.status_code == 200
    item = resp.json()["items"][0]
    assert item["title"] == "Ngày hội bảo tồn"
    assert isinstance(item["starts_at"], str)  # datetime -> iso
    assert item["ends_at"] is None
    assert item["participant_count"] == 12


def test_events_db_missing_table_503(monkeypatch):
    def boom(status, limit, offset):
        raise psycopg.Error('relation "community.events" does not exist')

    monkeypatch.setattr(fe, "fetch_events", boom)

    resp = client.get("/events")
    assert resp.status_code == 503
    assert "DB_CHUA_DU" in resp.json()["detail"]


# ---------- Challenges ----------

def test_challenges_success(monkeypatch):
    monkeypatch.setattr(
        fe,
        "fetch_challenges",
        lambda status, limit, offset: [
            {
                "id": uuid.uuid4(),
                "title": "Ghi 10 loài",
                "description": "...",
                "starts_at": NOW,
                "ends_at": NOW,
                "reward_xp": 100,
                "status": "active",
                "participant_count": 5,
            }
        ],
    )

    resp = client.get("/challenges?status=active")

    assert resp.status_code == 200
    item = resp.json()["items"][0]
    assert item["reward_xp"] == 100
    assert isinstance(item["starts_at"], str)


# ---------- Badges ----------

def test_badges_success(monkeypatch):
    monkeypatch.setattr(
        fe,
        "fetch_badges",
        lambda limit: [
            {
                "code": "first_scan",
                "name": "Lần quét đầu",
                "description": "Quet lan dau tien",
                "icon_object_key": "badges/first.png",
            }
        ],
    )

    resp = client.get("/badges")

    assert resp.status_code == 200
    assert resp.json()["items"][0]["code"] == "first_scan"
