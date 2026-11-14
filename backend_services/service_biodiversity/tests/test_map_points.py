# tests/test_map_points.py
# Test GET /species/map/points — MOCK fetch_map_points (khong doc PostGIS that).

# Nạp thành phần cần dùng: sys.
import sys
# Nạp thành phần cần dùng: Path.
from pathlib import Path

# Nạp thành phần cần dùng: psycopg.
import psycopg
# Nạp thành phần cần dùng: TestClient.
from fastapi.testclient import TestClient

# Gọi sys.path.insert để thực hiện bước xử lý.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Nạp thành phần cần dùng: app.
from app.main import app  # noqa: E402
# Nạp thành phần cần dùng: species.
from app.routes import species as m  # noqa: E402

# Gán giá trị cho client.
client = TestClient(app)

# Gán giá trị cho FAKE_POINT.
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


# Định nghĩa hàm test_map_points_bbox_success và các bước xử lý của hàm.
def test_map_points_bbox_success(monkeypatch):
    # Gán giá trị cho seen.
    seen = {}

    # Định nghĩa hàm fake_fetch và các bước xử lý của hàm.
    def fake_fetch(bbox, center, limit):
        # Gán giá trị cho seen['bbox'].
        seen["bbox"] = bbox
        # Gán giá trị cho seen['center'].
        seen["center"] = center
        # Trả kết quả cho nơi gọi hàm.
        return [dict(FAKE_POINT)]

    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_map_points", fake_fetch)

    # Gán giá trị cho resp.
    resp = client.get("/species/map/points?bbox=105.8,20.9,106.0,21.1")

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 200
    # Gán giá trị cho body.
    body = resp.json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["count"] == 1
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["points"][0]["species_key"] == "crepe_myrtle"
    # bbox da duoc parse thanh tuple 4 float
    assert seen["bbox"] == (105.8, 20.9, 106.0, 21.1)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert seen["center"] is None


# Định nghĩa hàm test_map_points_radius_success và các bước xử lý của hàm.
def test_map_points_radius_success(monkeypatch):
    # Gán giá trị cho seen.
    seen = {}

    # Định nghĩa hàm fake_fetch và các bước xử lý của hàm.
    def fake_fetch(bbox, center, limit):
        # Gán giá trị cho seen['bbox'].
        seen["bbox"] = bbox
        # Gán giá trị cho seen['center'].
        seen["center"] = center
        # Trả kết quả cho nơi gọi hàm.
        return []

    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_map_points", fake_fetch)

    # Gán giá trị cho resp.
    resp = client.get("/species/map/points?lat=21.0&lng=105.8&radius_km=5")

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 200
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert seen["bbox"] is None
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert seen["center"] == (105.8, 21.0, 5000.0)  # km -> m


# Định nghĩa hàm test_map_points_no_filter và các bước xử lý của hàm.
def test_map_points_no_filter(monkeypatch):
    # Định nghĩa hàm fake_fetch và các bước xử lý của hàm.
    def fake_fetch(bbox, center, limit):
        # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
        assert bbox is None and center is None
        # Trả kết quả cho nơi gọi hàm.
        return []

    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_map_points", fake_fetch)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert client.get("/species/map/points").status_code == 200


# Định nghĩa hàm test_map_points_bad_bbox và các bước xử lý của hàm.
def test_map_points_bad_bbox():
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert client.get("/species/map/points?bbox=1,2,3").status_code == 400
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert (
        client.get("/species/map/points?bbox=abc,def,ghi,jkl").status_code == 400
    )
    # min > max -> sai
    assert (
        client.get("/species/map/points?bbox=106.0,21.1,105.8,20.9").status_code == 400
    )


# Định nghĩa hàm test_map_points_conflict_filters và các bước xử lý của hàm.
def test_map_points_conflict_filters():
    # Gán giá trị cho resp.
    resp = client.get(
        "/species/map/points?bbox=105.8,20.9,106.0,21.1&lat=21.0&lng=105.8"
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 400
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "CHON_1" in resp.json()["detail"]


# Định nghĩa hàm test_map_points_half_center_rejected và các bước xử lý của hàm.
def test_map_points_half_center_rejected():
    # Gán giá trị cho resp.
    resp = client.get("/species/map/points?lat=21.0")  # thieu lng
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 400
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "THIEU" in resp.json()["detail"]


# Định nghĩa hàm test_map_points_bad_radius và các bước xử lý của hàm.
def test_map_points_bad_radius():
    # Gán giá trị cho resp.
    resp = client.get("/species/map/points?lat=21.0&lng=105.8&radius_km=9999")
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 400
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "BAN_KINH_SAI" in resp.json()["detail"]


# Định nghĩa hàm test_map_points_postgis_missing_503 và các bước xử lý của hàm.
def test_map_points_postgis_missing_503(monkeypatch):
    # Định nghĩa hàm boom và các bước xử lý của hàm.
    def boom(bbox, center, limit):
        # Báo lỗi để nơi gọi xử lý.
        raise psycopg.Error(
            'column o.geom does not exist'
        )

    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_map_points", boom)

    # Gán giá trị cho resp.
    resp = client.get("/species/map/points")

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 503
    # Gán giá trị cho detail.
    detail = resp.json()["detail"]
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "DB_CHUA_DU" in detail
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "02_postgis_patch.sql" in detail


# Định nghĩa hàm test_map_points_other_db_error_500 và các bước xử lý của hàm.
def test_map_points_other_db_error_500(monkeypatch):
    # Định nghĩa hàm boom và các bước xử lý của hàm.
    def boom(bbox, center, limit):
        # Báo lỗi để nơi gọi xử lý.
        raise psycopg.Error("ket noi that bai")

    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_map_points", boom)

    # Gán giá trị cho resp.
    resp = client.get("/species/map/points")
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 500
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "DB_LOI" in resp.json()["detail"]
