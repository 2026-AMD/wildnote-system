# tests/test_xp.py
# Test API XP/Level — MOCK data-access, khong doc/ ghi database that.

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
# Nạp thành phần cần dùng: HTTPException.
from fastapi import HTTPException
# Nạp thành phần cần dùng: TestClient.
from fastapi.testclient import TestClient

# Gọi sys.path.insert để thực hiện bước xử lý.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Nạp thành phần cần dùng: app.
from app.main import app  # noqa: E402
# Nạp thành phần cần dùng: xp.
from app.routes import xp as m  # noqa: E402

# Gán giá trị cho client.
client = TestClient(app)

# Gán giá trị cho NOW.
NOW = datetime(2026, 10, 22, 8, 0, tzinfo=timezone.utc)

# Gán giá trị cho LEVELS.
LEVELS = [
    {"level": 1, "xp_required": 0, "badge_code": None},
    {"level": 2, "xp_required": 50, "badge_code": None},
    {"level": 3, "xp_required": 150, "badge_code": "level_3_badge"},
]


# ---------- POST /xp/award ----------

# Định nghĩa hàm test_award_scan_confirm_success và các bước xử lý của hàm.
def test_award_scan_confirm_success(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "validate_scan_confirm", lambda u, s: None)
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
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

    # Gán giá trị cho resp.
    resp = client.post(
        "/xp/award",
        json={
            "user_id": str(uuid.uuid4()),
            "reason": "scan_confirm",
            "source_id": str(uuid.uuid4()),
        },
    )

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 200
    # Gán giá trị cho body.
    body = resp.json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["awarded_xp"] == 50
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["leveled_up"] is True
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["badges_awarded"] == ["level_3_badge"]


# Định nghĩa hàm test_award_journal_save và các bước xử lý của hàm.
def test_award_journal_save(monkeypatch):
    # Gán giá trị cho seen.
    seen = {}

    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "validate_journal_source", lambda u, s: None)

    # Định nghĩa hàm fake_record và các bước xử lý của hàm.
    def fake_record(u, reason, stype, sid, points):
        # Gọi seen.update để thực hiện bước xử lý.
        seen.update(reason=reason, stype=stype, points=points)
        # Trả kết quả cho nơi gọi hàm.
        return {
            "awarded_xp": 50,
            "already_awarded": False,
            "total_xp": 50,
            "level": 2,
            "leveled_up": True,
            "badges_awarded": [],
        }

    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "record_award", fake_record)

    # Gán giá trị cho resp.
    resp = client.post(
        "/xp/award",
        json={
            "user_id": str(uuid.uuid4()),
            "reason": "journal_save",
            "source_id": str(uuid.uuid4()),
        },
    )

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 200
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert seen["reason"] == "journal_save"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert seen["stype"] == "observation"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert seen["points"] == 50
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.json()["level"] == 2


# Định nghĩa hàm test_award_invalid_reason_422 và các bước xử lý của hàm.
def test_award_invalid_reason_422():
    # Gán giá trị cho resp.
    resp = client.post(
        "/xp/award",
        json={
            "user_id": str(uuid.uuid4()),
            "reason": "hack_xp",
            "source_id": str(uuid.uuid4()),
        },
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 422  # Literal reject


# Định nghĩa hàm test_award_scan_not_confirmed_409 và các bước xử lý của hàm.
def test_award_scan_not_confirmed_409(monkeypatch):
    # Định nghĩa hàm deny và các bước xử lý của hàm.
    def deny(u, s):
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=409, detail="CHUA_XAC_NHAN_LOAI")

    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "validate_scan_confirm", deny)

    # Gán giá trị cho resp.
    resp = client.post(
        "/xp/award",
        json={
            "user_id": str(uuid.uuid4()),
            "reason": "scan_confirm",
            "source_id": str(uuid.uuid4()),
        },
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 409
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.json()["detail"] == "CHUA_XAC_NHAN_LOAI"


# Định nghĩa hàm test_award_db_missing_patch_503 và các bước xử lý của hàm.
def test_award_db_missing_patch_503(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "validate_scan_confirm", lambda u, s: None)

    # Định nghĩa hàm boom và các bước xử lý của hàm.
    def boom(u, r, st, sid, p):
        # Báo lỗi để nơi gọi xử lý.
        raise psycopg.Error('relation "community.user_xp" does not exist')

    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "record_award", boom)

    # Gán giá trị cho resp.
    resp = client.post(
        "/xp/award",
        json={
            "user_id": str(uuid.uuid4()),
            "reason": "scan_confirm",
            "source_id": str(uuid.uuid4()),
        },
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 503
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "03_xp_levels.sql" in resp.json()["detail"]


# ---------- POST /challenges/{id}/complete ----------

# Định nghĩa hàm test_challenge_complete_success và các bước xử lý của hàm.
def test_challenge_complete_success(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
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

    # Gán giá trị cho resp.
    resp = client.post(
        f"/challenges/{uuid.uuid4()}/complete",
        json={"user_id": str(uuid.uuid4())},
    )

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 200
    # Gán giá trị cho body.
    body = resp.json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["awarded_xp"] == 200
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["badges_awarded"] == ["challenge_badge"]


# Định nghĩa hàm test_challenge_complete_not_joined_409 và các bước xử lý của hàm.
def test_challenge_complete_not_joined_409(monkeypatch):
    # Định nghĩa hàm deny và các bước xử lý của hàm.
    def deny(cid, uid):
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=409, detail="CHUA_THAM_GIA_THU_THACH")

    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "complete_challenge_tx", deny)

    # Gán giá trị cho resp.
    resp = client.post(
        f"/challenges/{uuid.uuid4()}/complete",
        json={"user_id": str(uuid.uuid4())},
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 409


# ---------- GET /xp/{user_id} ----------

# Định nghĩa hàm test_xp_progress_mid_level và các bước xử lý của hàm.
def test_xp_progress_mid_level(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(
        m,
        "fetch_user_xp",
        lambda uid: {"user_id": str(uid), "total_xp": 100, "level": 2},
    )
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_levels", lambda: LEVELS)

    # Gán giá trị cho resp.
    resp = client.get(f"/xp/{uuid.uuid4()}")

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 200
    # Gán giá trị cho body.
    body = resp.json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["total_xp"] == 100
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["level"] == 2
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["xp_this_level"] == 50   # 100 - nguong level 2 (50)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["xp_to_next_level"] == 50  # 150 - 100
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["next_level"] == 3
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["percent"] == 50.0


# Định nghĩa hàm test_xp_progress_new_user_defaults và các bước xử lý của hàm.
def test_xp_progress_new_user_defaults(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(
        m, "fetch_user_xp", lambda uid: {"user_id": str(uid), "total_xp": 0, "level": 1}
    )
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_levels", lambda: LEVELS)

    # Gán giá trị cho resp.
    resp = client.get(f"/xp/{uuid.uuid4()}")
    # Gán giá trị cho body.
    body = resp.json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["level"] == 1
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["xp_this_level"] == 0
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["xp_to_next_level"] == 50


# Định nghĩa hàm test_xp_progress_max_level và các bước xử lý của hàm.
def test_xp_progress_max_level(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(
        m, "fetch_user_xp", lambda uid: {"user_id": str(uid), "total_xp": 150, "level": 3}
    )
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_levels", lambda: LEVELS)

    # Gán giá trị cho resp.
    resp = client.get(f"/xp/{uuid.uuid4()}")
    # Gán giá trị cho body.
    body = resp.json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["next_level"] is None
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["xp_to_next_level"] is None
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["percent"] == 100.0


# ---------- GET /levels ----------

# Định nghĩa hàm test_list_levels và các bước xử lý của hàm.
def test_list_levels(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_levels", lambda: LEVELS)

    # Gán giá trị cho resp.
    resp = client.get("/levels")

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 200
    # Gán giá trị cho body.
    body = resp.json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["count"] == 3
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["items"][2]["badge_code"] == "level_3_badge"
