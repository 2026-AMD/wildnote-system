# tests/test_community_reads.py
# Test leaderboard / events / challenges / badges — MOCK data-access.

# Nạp thành phần cần dùng: sys.
import sys
# Nạp thành phần cần dùng: uuid.
import uuid
# Nạp thành phần cần dùng: datetime, timezone.
from datetime import datetime, timezone
# Nạp thành phần cần dùng: Path.
from pathlib import Path

# Nạp thành phần cần dùng: psycopg.
import psycopg
# Nạp thành phần cần dùng: pytest.
import pytest
# Nạp thành phần cần dùng: TestClient.
from fastapi.testclient import TestClient

# Gọi sys.path.insert để thực hiện bước xử lý.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Nạp thành phần cần dùng: app.
from app.main import app  # noqa: E402
# Nạp thành phần cần dùng: feed_events.
from app.routes import feed_events as fe  # noqa: E402
# Nạp thành phần cần dùng: leaderboard.
from app.routes import leaderboard as lb  # noqa: E402

# Gán giá trị cho client.
client = TestClient(app)

# Gán giá trị cho NOW.
NOW = datetime(2026, 11, 1, 7, 0, tzinfo=timezone.utc)


# ---------- Leaderboard ----------

# Định nghĩa hàm test_leaderboard_success và các bước xử lý của hàm.
def test_leaderboard_success(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(
        lb,
        "fetch_leaderboard",
        lambda limit: [
            {"user_id": uuid.uuid4(), "display_name": "Phuc", "total_xp": 500, "rank": 1},
            {"user_id": uuid.uuid4(), "display_name": "Thang", "total_xp": 300, "rank": 2},
        ],
    )

    # Gán giá trị cho resp.
    resp = client.get("/leaderboard")

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 200
    # Gán giá trị cho body.
    body = resp.json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["count"] == 2
    # Gán giá trị cho top.
    top = body["items"][0]
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert top["rank"] == 1
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert top["total_xp"] == 500
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert isinstance(top["user_id"], str)  # UUID -> str


# Định nghĩa hàm test_leaderboard_view_missing_returns_503 và các bước xử lý của hàm.
def test_leaderboard_view_missing_returns_503(monkeypatch):
    # Định nghĩa hàm boom và các bước xử lý của hàm.
    def boom(limit):
        # Báo lỗi để nơi gọi xử lý.
        raise psycopg.Error(
            'relation "community.v_leaderboard_top" does not exist'
        )

    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(lb, "fetch_leaderboard", boom)

    # Gán giá trị cho resp.
    resp = client.get("/leaderboard")

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 503
    # Gán giá trị cho detail.
    detail = resp.json()["detail"]
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "VIEW_CHUA_TAO" in detail
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "02_postgis_patch.sql" in detail  # huong dan khac phuc ro rang


# Định nghĩa hàm test_leaderboard_invalid_limit và các bước xử lý của hàm.
def test_leaderboard_invalid_limit():
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert client.get("/leaderboard?limit=0").status_code == 422
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert client.get("/leaderboard?limit=101").status_code == 422


# ---------- Events ----------

# Định nghĩa hàm test_events_success và các bước xử lý của hàm.
def test_events_success(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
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

    # Gán giá trị cho resp.
    resp = client.get("/events")

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 200
    # Gán giá trị cho item.
    item = resp.json()["items"][0]
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert item["title"] == "Ngày hội bảo tồn"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert isinstance(item["starts_at"], str)  # datetime -> iso
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert item["ends_at"] is None
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert item["participant_count"] == 12


# Định nghĩa hàm test_events_db_missing_table_503 và các bước xử lý của hàm.
def test_events_db_missing_table_503(monkeypatch):
    # Định nghĩa hàm boom và các bước xử lý của hàm.
    def boom(status, limit, offset):
        # Báo lỗi để nơi gọi xử lý.
        raise psycopg.Error('relation "community.events" does not exist')

    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(fe, "fetch_events", boom)

    # Gán giá trị cho resp.
    resp = client.get("/events")
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 503
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "DB_CHUA_DU" in resp.json()["detail"]


# ---------- Challenges ----------

# Định nghĩa hàm test_challenges_success và các bước xử lý của hàm.
def test_challenges_success(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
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

    # Gán giá trị cho resp.
    resp = client.get("/challenges?status=active")

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 200
    # Gán giá trị cho item.
    item = resp.json()["items"][0]
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert item["reward_xp"] == 100
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert isinstance(item["starts_at"], str)


# ---------- Badges ----------

# Định nghĩa hàm test_badges_success và các bước xử lý của hàm.
def test_badges_success(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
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

    # Gán giá trị cho resp.
    resp = client.get("/badges")

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 200
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.json()["items"][0]["code"] == "first_scan"
