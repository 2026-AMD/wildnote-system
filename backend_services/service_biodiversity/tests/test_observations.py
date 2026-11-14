# tests/test_observations.py
# Test POST /observations + GET /observations/mine — MOCK data-access.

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
# Nạp thành phần cần dùng: current_principal.
from app.core.authentication import current_principal  # noqa: E402
# Nạp thành phần cần dùng: observations.
from app.routes import observations as m  # noqa: E402

# Gán giá trị cho client.
client = TestClient(app)

# Gán giá trị cho NOW.
NOW = datetime(2026, 10, 22, 7, 0, tzinfo=timezone.utc)
# Gán giá trị cho TEST_USER_ID.
TEST_USER_ID = uuid.uuid4()

# Gán giá trị cho CREATED_ROW.
CREATED_ROW = {
    "id": uuid.uuid4(),
    "user_id": TEST_USER_ID,
    "species_key": "crepe_myrtle",
    "scan_id": None,
    "latitude": 21.0285,
    "longitude": 105.8542,
    "observed_at": NOW,
    "notes": "Thay tai cong vien",
    "visibility": "public",
    "status": "pending",
    "created_at": NOW,
}

# Gán giá trị cho VALID_BODY.
VALID_BODY = {
    "user_id": str(TEST_USER_ID),
    "species_key": "crepe_myrtle",
    "latitude": 21.0285,
    "longitude": 105.8542,
    "notes": "Thay tai cong vien",
}


@pytest.fixture(autouse=True)
def authenticated_user():
    # Gán giá trị cho app.dependency_overrides[current_principal].
    app.dependency_overrides[current_principal] = lambda: {
        "id": str(TEST_USER_ID),
        "roles": [],
        "permissions": [],
    }
    # Đánh giá biểu thức tại bước này.
    yield
    # Gọi app.dependency_overrides.pop để thực hiện bước xử lý.
    app.dependency_overrides.pop(current_principal, None)


# Định nghĩa hàm test_save_observation_success và các bước xử lý của hàm.
def test_save_observation_success(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "species_exists", lambda key: True)
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "create_observation", lambda payload: dict(CREATED_ROW))

    # Gán giá trị cho resp.
    resp = client.post("/observations", json=VALID_BODY)

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 201
    # Gán giá trị cho body.
    body = resp.json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert isinstance(body["id"], str)  # UUID -> str
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert isinstance(body["observed_at"], str)  # datetime -> iso
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["species_key"] == "crepe_myrtle"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["status"] == "pending"
    # khong leak SQL/ password
    assert "password" not in str(body).lower()


# Định nghĩa hàm test_save_observation_species_not_found và các bước xử lý của hàm.
def test_save_observation_species_not_found(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "species_exists", lambda key: False)

    # Gán giá trị cho resp.
    resp = client.post("/observations", json=VALID_BODY)

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 404
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.json()["detail"] == "LOAI_KHONG_TON_TAI"


# Định nghĩa hàm test_save_observation_bad_coords và các bước xử lý của hàm.
def test_save_observation_bad_coords(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "species_exists", lambda key: True)

    # Gán giá trị cho bad.
    bad = dict(VALID_BODY, latitude=999.0)
    # Gán giá trị cho resp.
    resp = client.post("/observations", json=bad)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 400
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.json()["detail"] == "TOA_DO_SAI"


# Định nghĩa hàm test_save_observation_bad_visibility và các bước xử lý của hàm.
def test_save_observation_bad_visibility(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "species_exists", lambda key: True)

    # Gán giá trị cho bad.
    bad = dict(VALID_BODY, visibility="xyz")
    # Gán giá trị cho resp.
    resp = client.post("/observations", json=bad)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 400
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.json()["detail"] == "VISIBILITY_SAI"


# Định nghĩa hàm test_save_observation_db_error và các bước xử lý của hàm.
def test_save_observation_db_error(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "species_exists", lambda key: True)

    # Định nghĩa hàm boom và các bước xử lý của hàm.
    def boom(payload):
        # Báo lỗi để nơi gọi xử lý.
        raise psycopg.Error("ket noi that bai")

    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "create_observation", boom)

    # Gán giá trị cho resp.
    resp = client.post("/observations", json=VALID_BODY)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 500
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "DB_LOI" in resp.json()["detail"]


# Định nghĩa hàm test_save_observation_rejects_another_user và các bước xử lý của hàm.
def test_save_observation_rejects_another_user():
    # Gán giá trị cho body.
    body = dict(VALID_BODY, user_id=str(uuid.uuid4()))
    # Gán giá trị cho response.
    response = client.post("/observations", json=body)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 403


# Định nghĩa hàm test_my_observations_success và các bước xử lý của hàm.
def test_my_observations_success(monkeypatch):
    # Gán giá trị cho row.
    row = dict(CREATED_ROW, common_name="Tường vi")
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_user_observations", lambda uid, limit, offset: [row])

    # Gán giá trị cho resp.
    resp = client.get(f"/observations/mine?user_id={VALID_BODY['user_id']}")

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 200
    # Gán giá trị cho body.
    body = resp.json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["count"] == 1
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["items"][0]["common_name"] == "Tường vi"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert isinstance(body["items"][0]["id"], str)


# Định nghĩa hàm test_my_observations_uses_authenticated_user_id và các bước xử lý của hàm.
def test_my_observations_uses_authenticated_user_id(monkeypatch):
    # Gán giá trị cho requested_ids.
    requested_ids = []
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(
        m,
        "fetch_user_observations",
        lambda uid, limit, offset: requested_ids.append(uid) or [],
    )

    # Gán giá trị cho response.
    response = client.get("/observations/mine")

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert requested_ids == [TEST_USER_ID]


# Định nghĩa hàm test_my_observations_rejects_another_user và các bước xử lý của hàm.
def test_my_observations_rejects_another_user():
    # Gán giá trị cho response.
    response = client.get(f"/observations/mine?user_id={uuid.uuid4()}")
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 403
