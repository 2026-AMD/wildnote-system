# tests/test_map_points.py
# Test GET /species/map/points — MOCK fetch_map_points (khong doc PostGIS that).

import sys
from pathlib import Path

import psycopg
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import app  # noqa: E402
from app.routes import species as m  # noqa: E402

client = TestClient(app)

FAKE_POINT = {
    "latitude": 21.0285,
    "longitude": 105.8542,
    "locality": "Hà Nội",
    "country_code": "VN",
    "observed_on": "2024-01-01",
    "source": "gbif",
    "species_key": "crepe_myrtle",
    "common_name": "Tường vi",
}


def test_map_points_bbox_success(monkeypatch):
    seen = {}

    def fake_fetch(bbox, center, limit):
        seen["bbox"] = bbox
        seen["center"] = center
        return [dict(FAKE_POINT)]

    monkeypatch.setattr(m, "fetch_map_points", fake_fetch)

    resp = client.get("/species/map/points?bbox=105.8,20.9,106.0,21.1")

    assert resp.status_code == 200
    body = resp.json()
    assert body["count"] == 1
    assert body["points"][0]["species_key"] == "crepe_myrtle"
    # bbox da duoc parse thanh tuple 4 float
    assert seen["bbox"] == (105.8, 20.9, 106.0, 21.1)
    assert seen["center"] is None


def test_map_points_radius_success(monkeypatch):
    seen = {}

    def fake_fetch(bbox, center, limit):
        seen["bbox"] = bbox
        seen["center"] = center
        return []

    monkeypatch.setattr(m, "fetch_map_points", fake_fetch)

    resp = client.get("/species/map/points?lat=21.0&lng=105.8&radius_km=5")

    assert resp.status_code == 200
    assert seen["bbox"] is None
    assert seen["center"] == (105.8, 21.0, 5000.0)  # km -> m


def test_map_points_no_filter(monkeypatch):
    def fake_fetch(bbox, center, limit):
        assert bbox is None and center is None
        return []

    monkeypatch.setattr(m, "fetch_map_points", fake_fetch)
    assert client.get("/species/map/points").status_code == 200


def test_map_points_bad_bbox():
    assert client.get("/species/map/points?bbox=1,2,3").status_code == 400
    assert (
        client.get("/species/map/points?bbox=abc,def,ghi,jkl").status_code == 400
    )
    # min > max -> sai
    assert (
        client.get("/species/map/points?bbox=106.0,21.1,105.8,20.9").status_code == 400
    )


def test_map_points_conflict_filters():
    resp = client.get(
        "/species/map/points?bbox=105.8,20.9,106.0,21.1&lat=21.0&lng=105.8"
    )
    assert resp.status_code == 400
    assert "CHON_1" in resp.json()["detail"]


def test_map_points_half_center_rejected():
    resp = client.get("/species/map/points?lat=21.0")  # thieu lng
    assert resp.status_code == 400
    assert "THIEU" in resp.json()["detail"]


def test_map_points_bad_radius():
    resp = client.get("/species/map/points?lat=21.0&lng=105.8&radius_km=9999")
    assert resp.status_code == 400
    assert "BAN_KINH_SAI" in resp.json()["detail"]


def test_map_points_postgis_missing_503(monkeypatch):
    def boom(bbox, center, limit):
        raise psycopg.Error(
            'column o.geom does not exist'
        )

    monkeypatch.setattr(m, "fetch_map_points", boom)

    resp = client.get("/species/map/points")

    assert resp.status_code == 503
    detail = resp.json()["detail"]
    assert "DB_CHUA_DU" in detail
    assert "02_postgis_patch.sql" in detail


def test_map_points_other_db_error_500(monkeypatch):
    def boom(bbox, center, limit):
        raise psycopg.Error("ket noi that bai")

    monkeypatch.setattr(m, "fetch_map_points", boom)

    resp = client.get("/species/map/points")
    assert resp.status_code == 500
    assert "DB_LOI" in resp.json()["detail"]
