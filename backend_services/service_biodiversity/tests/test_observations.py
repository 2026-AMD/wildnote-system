# tests/test_observations.py
# Test POST /observations + GET /observations/mine — MOCK data-access.

import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import app  # noqa: E402
from app.core.authentication import current_principal  # noqa: E402
from app.routes import observations as m  # noqa: E402

client = TestClient(app)

NOW = datetime(2026, 10, 22, 7, 0, tzinfo=timezone.utc)
TEST_USER_ID = uuid.uuid4()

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

VALID_BODY = {
    "user_id": str(TEST_USER_ID),
    "species_key": "crepe_myrtle",
    "latitude": 21.0285,
    "longitude": 105.8542,
    "notes": "Thay tai cong vien",
}


@pytest.fixture(autouse=True)
def authenticated_user():
    app.dependency_overrides[current_principal] = lambda: {
        "id": str(TEST_USER_ID),
        "roles": [],
        "permissions": [],
    }
    yield
    app.dependency_overrides.pop(current_principal, None)


def test_save_observation_success(monkeypatch):
    monkeypatch.setattr(m, "species_exists", lambda key: True)
    monkeypatch.setattr(m, "create_observation", lambda payload: dict(CREATED_ROW))

    resp = client.post("/observations", json=VALID_BODY)

    assert resp.status_code == 201
    body = resp.json()
    assert isinstance(body["id"], str)  # UUID -> str
    assert isinstance(body["observed_at"], str)  # datetime -> iso
    assert body["species_key"] == "crepe_myrtle"
    assert body["status"] == "pending"
    # khong leak SQL/ password
    assert "password" not in str(body).lower()


def test_save_observation_species_not_found(monkeypatch):
    monkeypatch.setattr(m, "species_exists", lambda key: False)

    resp = client.post("/observations", json=VALID_BODY)

    assert resp.status_code == 404
    assert resp.json()["detail"] == "LOAI_KHONG_TON_TAI"


def test_save_observation_bad_coords(monkeypatch):
    monkeypatch.setattr(m, "species_exists", lambda key: True)

    bad = dict(VALID_BODY, latitude=999.0)
    resp = client.post("/observations", json=bad)
    assert resp.status_code == 400
    assert resp.json()["detail"] == "TOA_DO_SAI"


def test_save_observation_bad_visibility(monkeypatch):
    monkeypatch.setattr(m, "species_exists", lambda key: True)

    bad = dict(VALID_BODY, visibility="xyz")
    resp = client.post("/observations", json=bad)
    assert resp.status_code == 400
    assert resp.json()["detail"] == "VISIBILITY_SAI"


def test_save_observation_db_error(monkeypatch):
    monkeypatch.setattr(m, "species_exists", lambda key: True)

    def boom(payload):
        raise psycopg.Error("ket noi that bai")

    monkeypatch.setattr(m, "create_observation", boom)

    resp = client.post("/observations", json=VALID_BODY)
    assert resp.status_code == 500
    assert "DB_LOI" in resp.json()["detail"]


def test_save_observation_rejects_another_user():
    body = dict(VALID_BODY, user_id=str(uuid.uuid4()))
    response = client.post("/observations", json=body)
    assert response.status_code == 403


def test_my_observations_success(monkeypatch):
    row = dict(CREATED_ROW, common_name="Tường vi")
    monkeypatch.setattr(m, "fetch_user_observations", lambda uid, limit, offset: [row])

    resp = client.get(f"/observations/mine?user_id={VALID_BODY['user_id']}")

    assert resp.status_code == 200
    body = resp.json()
    assert body["count"] == 1
    assert body["items"][0]["common_name"] == "Tường vi"
    assert isinstance(body["items"][0]["id"], str)


def test_my_observations_uses_authenticated_user_id(monkeypatch):
    requested_ids = []
    monkeypatch.setattr(
        m,
        "fetch_user_observations",
        lambda uid, limit, offset: requested_ids.append(uid) or [],
    )

    response = client.get("/observations/mine")

    assert response.status_code == 200
    assert requested_ids == [TEST_USER_ID]


def test_my_observations_rejects_another_user():
    response = client.get(f"/observations/mine?user_id={uuid.uuid4()}")
    assert response.status_code == 403
