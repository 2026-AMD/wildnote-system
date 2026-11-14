# tests/test_scans.py
# Test GET /scans — MOCK data-access, khong doc/ ghi database that.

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
# Nạp thành phần cần dùng: scans.
from app.routes import scans as m  # noqa: E402

# Gán giá trị cho client.
client = TestClient(app)

# Gán giá trị cho NOW.
NOW = datetime(2026, 10, 21, 8, 0, tzinfo=timezone.utc)

# Gán giá trị cho FAKE_ROWS.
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


# Định nghĩa hàm test_list_scans_success và các bước xử lý của hàm.
def test_list_scans_success(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_scans", lambda user_id, limit, offset: list(FAKE_ROWS))
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_scan_count", lambda user_id: 2)

    # Gán giá trị cho resp.
    resp = client.get("/scans")

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 200
    # Gán giá trị cho body.
    body = resp.json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["total"] == 2
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert len(body["items"]) == 2
    # Gán giá trị cho item.
    item = body["items"][0]
    # UUID/ datetime da duoc convert sang JSON
    assert isinstance(item["id"], str)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert isinstance(item["created_at"], str)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert item["selected_species_key"] == "crepe_myrtle"
    # khong truong thong tin nhay cam
    assert "password" not in str(body).lower()


# Định nghĩa hàm test_list_scans_filter_by_user và các bước xử lý của hàm.
def test_list_scans_filter_by_user(monkeypatch):
    # Gán giá trị cho seen.
    seen = {}

    # Định nghĩa hàm fake_fetch và các bước xử lý của hàm.
    def fake_fetch(user_id, limit, offset):
        # Gán giá trị cho seen['user_id'].
        seen["user_id"] = user_id
        # Trả kết quả cho nơi gọi hàm.
        return []

    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_scans", fake_fetch)
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_scan_count", lambda user_id: 0)

    # Gán giá trị cho uid.
    uid = uuid.uuid4()
    # Gán giá trị cho resp.
    resp = client.get(f"/scans?user_id={uid}&limit=5&offset=10")

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 200
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert seen["user_id"] == uid
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.json()["limit"] == 5
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.json()["offset"] == 10


# Định nghĩa hàm test_list_scans_invalid_params và các bước xử lý của hàm.
def test_list_scans_invalid_params():
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert client.get("/scans?limit=0").status_code == 422  # ge=1
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert client.get("/scans?offset=-1").status_code == 422  # ge=0
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert client.get("/scans?user_id=khong-phai-uuid").status_code == 422


# Định nghĩa hàm test_list_scans_db_error và các bước xử lý của hàm.
def test_list_scans_db_error(monkeypatch):
    # Định nghĩa hàm boom và các bước xử lý của hàm.
    def boom(user_id, limit, offset):
        # Báo lỗi để nơi gọi xử lý.
        raise psycopg.Error("ket noi that bai")

    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_scans", boom)
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_scan_count", lambda user_id: 0)

    # Gán giá trị cho resp.
    resp = client.get("/scans")
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 500
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "DB_LOI" in resp.json()["detail"]


# ---------- POST /scans/{id}/confirm ----------

# Định nghĩa hàm test_scan_confirm_success và các bước xử lý của hàm.
def test_scan_confirm_success(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "species_exists", lambda key: True)
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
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

    # Gán giá trị cho sid.
    sid = uuid.uuid4()
    # Gán giá trị cho uid.
    uid = uuid.uuid4()
    # Gán giá trị cho resp.
    resp = client.post(
        f"/scans/{sid}/confirm",
        json={"user_id": str(uid), "species_key": "crepe_myrtle"},
    )

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 200
    # Gán giá trị cho body.
    body = resp.json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["status"] == "completed"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["selected_species_key"] == "crepe_myrtle"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert isinstance(body["id"], str)


# Định nghĩa hàm test_scan_confirm_species_not_found và các bước xử lý của hàm.
def test_scan_confirm_species_not_found(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "species_exists", lambda key: False)

    # Gán giá trị cho resp.
    resp = client.post(
        f"/scans/{uuid.uuid4()}/confirm",
        json={"user_id": str(uuid.uuid4()), "species_key": "khong_co"},
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 404
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.json()["detail"] == "LOAI_KHONG_TON_TAI"


# Định nghĩa hàm test_scan_confirm_not_owner_404 và các bước xử lý của hàm.
def test_scan_confirm_not_owner_404(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "species_exists", lambda key: True)
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "confirm_scan", lambda sid, uid, key: None)

    # Gán giá trị cho resp.
    resp = client.post(
        f"/scans/{uuid.uuid4()}/confirm",
        json={"user_id": str(uuid.uuid4()), "species_key": "crepe_myrtle"},
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 404
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "SCAN_KHONG_TON_TAI_HOAC_KHONG_PHAI_CUA_BAN" in resp.json()["detail"]
