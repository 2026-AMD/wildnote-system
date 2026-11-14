# tests/test_species_details.py
# Test endpoint GET /species/{key}/details — MOCK data-access (khong ghi/ doc DB that).

# Nạp thành phần cần dùng: sys.
import sys
# Nạp thành phần cần dùng: Path.
from pathlib import Path

# Nạp thành phần cần dùng: pytest.
import pytest
# Nạp thành phần cần dùng: TestClient.
from fastapi.testclient import TestClient

# Gọi sys.path.insert để thực hiện bước xử lý.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Nạp thành phần cần dùng: app.
from app.main import app  # noqa: E402
# Nạp thành phần cần dùng: SpeciesCreateRequest, SpeciesUpdateRequest.
from app.routes.admin_mod import SpeciesCreateRequest, SpeciesUpdateRequest  # noqa: E402
# Nạp thành phần cần dùng: species.
from app.routes import species as m  # noqa: E402

# Gán giá trị cho client.
client = TestClient(app)

# Gán giá trị cho FAKE_SPECIES.
FAKE_SPECIES = {
    "species_key": "crepe_myrtle",
    "common_name": "Crepe myrtle — Tường vi (Lagerstroemia)",
    "scientific_name": "Lagerstroemia indica",
    "local_name": None,
    "color_description": "Lá xanh; hoa hồng/tím/đỏ/trắng.",
    "color_hex": "#F4A7C3",
    "habitat_description": None,
    "distribution_description": "Nam Á, Đông Nam Á.",
    "warning_text": "Tuân thủ hướng dẫn an toàn.",
    "description": "Chi cây gỗ hoặc cây bụi họ Bằng lăng.",
    "wikipedia_summary": "Lagerstroemia là chi cây gỗ...",
    "conservation_status": None,
    "created_at": None,
    "updated_at": None,
}

# Gán giá trị cho FAKE_COORDS.
FAKE_COORDS = [
    {
        "latitude": 21.0285,
        "longitude": 105.8542,
        "locality": "Hà Nội",
        "country_code": "VN",
        "observed_on": None,
        "source": "gbif",
    },
    {
        "latitude": 10.8231,
        "longitude": 106.6297,
        "locality": "TP. Hồ Chí Minh",
        "country_code": "VN",
        "observed_on": None,
        "source": "gbif",
    },
]


# Định nghĩa hàm test_species_details_success và các bước xử lý của hàm.
def test_species_details_success(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_species", lambda key: dict(FAKE_SPECIES))
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_coordinates", lambda key, limit: list(FAKE_COORDS))
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_coordinate_count", lambda key: 2)
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_media", lambda key: [])

    # Gán giá trị cho resp.
    resp = client.get("/species/crepe_myrtle/details")

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 200
    # Gán giá trị cho body.
    body = resp.json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["species_key"] == "crepe_myrtle"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["scientific_name"] == "Lagerstroemia indica"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["color_hex"] == "#F4A7C3"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["wikipedia_summary"]
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["coordinate_count"] == 2
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert len(body["coordinates"]) == 2
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["coordinates"][0]["country_code"] == "VN"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["image_url"] is None  # chua upload anh nao
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["media"] == []
    # khong bao gio tra password_hash/ internal fields
    assert "password" not in str(body).lower()


# Định nghĩa hàm test_species_details_404 và các bước xử lý của hàm.
def test_species_details_404(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_species", lambda key: None)

    # Gán giá trị cho resp.
    resp = client.get("/species/khong-ton-tai/details")

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 404
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "khong-ton-tai" in resp.json()["detail"]


# Định nghĩa hàm test_species_details_no_coordinates và các bước xử lý của hàm.
def test_species_details_no_coordinates(monkeypatch):
    # Gán giá trị cho fake.
    fake = dict(FAKE_SPECIES)
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_species", lambda key: fake)
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_coordinates", lambda key, limit: [])
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_coordinate_count", lambda key: 0)
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_media", lambda key: [])

    # Gán giá trị cho resp.
    resp = client.get("/species/crepe_myrtle/details")

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 200
    # Gán giá trị cho body.
    body = resp.json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["coordinates"] == []
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["coordinate_count"] == 0


# Định nghĩa hàm test_species_color_is_validated_for_admin_writes và các bước xử lý của hàm.
def test_species_color_is_validated_for_admin_writes():
    # Gán giá trị cho created.
    created = SpeciesCreateRequest(
        speciesKey="colored_species",
        commonName="Colored species",
        colorHex="#a1B2c3",
    )
    # Gán giá trị cho updated.
    updated = SpeciesUpdateRequest(colorHex="#A1B2C3")

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert created.colorHex == "#a1B2c3"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert updated.colorHex == "#A1B2C3"

    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with pytest.raises(ValueError):
        # Gọi SpeciesUpdateRequest để thực hiện bước xử lý.
        SpeciesUpdateRequest(colorHex="green")


# Định nghĩa hàm test_species_details_with_uploaded_media và các bước xử lý của hàm.
def test_species_details_with_uploaded_media(monkeypatch):
    """Anh admin upload phai len details voi image_url (truong client app lay ra)."""
    # Gán giá trị cho fake.
    fake = dict(FAKE_SPECIES)
    # Gán giá trị cho media.
    media = [
        {
            "id": "11111111-2222-3333-4444-555555555555",
            "alt_text": "Hoa tường vi",
            "photographer": "Phuc",
            "license_name": "CC BY-SA 4.0",
            "created_at": "2026-10-30T08:00:00+00:00",
            "image_url": "/species/crepe_myrtle/media/11111111-2222-3333-4444-555555555555",
        }
    ]
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_species", lambda key: fake)
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_coordinates", lambda key, limit: [])
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_coordinate_count", lambda key: 0)
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "fetch_media", lambda key: list(media))

    # Gán giá trị cho resp.
    resp = client.get("/species/crepe_myrtle/details")

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 200
    # Gán giá trị cho body.
    body = resp.json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["image_url"] == media[0]["image_url"]
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["media"][0]["alt_text"] == "Hoa tường vi"


# ---------- Wikipedia / GBIF parse (mock HTTP) ----------

# Định nghĩa hàm _fake_response và các bước xử lý của hàm.
def _fake_response(status_code=200, json_data=None):
    # Nạp thành phần cần dùng: types.
    import types

    # Gán giá trị cho resp.
    resp = types.SimpleNamespace()
    # Gán giá trị cho resp.status_code.
    resp.status_code = status_code
    # Gán giá trị cho resp.json.
    resp.json = lambda: json_data or {}
    # Trả kết quả cho nơi gọi hàm.
    return resp


# Định nghĩa hàm test_wikipedia_summary_vi và các bước xử lý của hàm.
def test_wikipedia_summary_vi(monkeypatch):
    # Nạp thành phần cần dùng: wikipedia.
    from app.core import wikipedia

    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(
        wikipedia,
        "_get",
        lambda url, params=None: _fake_response(
            200,
            {
                "title": "Lagerstroemia",
                "extract": "Lagerstroemia là chi cây gỗ thuộc họ Bằng lăng.",
                "content_urls": {"desktop": {"page": "https://vi.wikipedia.org/wiki/L"}},
            },
        ),
    )
    # Gán giá trị cho result.
    result = wikipedia.get_summary("Lagerstroemia")
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert result is not None
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert result["lang"] == "vi"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "Bằng lăng" in result["extract"]


# Định nghĩa hàm test_wikipedia_summary_fallback_en và các bước xử lý của hàm.
def test_wikipedia_summary_fallback_en(monkeypatch):
    # Nạp thành phần cần dùng: wikipedia.
    from app.core import wikipedia

    # Gán giá trị cho calls.
    calls = []

    # Định nghĩa hàm fake_get và các bước xử lý của hàm.
    def fake_get(url, params=None):
        # Gọi calls.append để thực hiện bước xử lý.
        calls.append(url)
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if "vi." in url:
            # Trả kết quả cho nơi gọi hàm.
            return _fake_response(404)
        # Trả kết quả cho nơi gọi hàm.
        return _fake_response(
            200, {"title": "Lagerstroemia", "extract": "A genus of flowering plants."}
        )

    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(wikipedia, "_get", fake_get)
    # Gán giá trị cho result.
    result = wikipedia.get_summary("Lagerstroemia")
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert result is not None
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert result["lang"] == "en"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert len(calls) == 2  # vi truoc, en sau


# Định nghĩa hàm test_gbif_match_species và các bước xử lý của hàm.
def test_gbif_match_species(monkeypatch):
    # Nạp thành phần cần dùng: gbif.
    from app.core import gbif

    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(
        gbif,
        "_get",
        lambda url, params=None: _fake_response(
            200,
            {
                "usageKey": 123456,
                "scientificName": "Lagerstroemia indica L.",
                "canonicalName": "Lagerstroemia indica",
                "confidence": 96,
                "matchType": "EXACT",
            },
        ),
    )
    # Gán giá trị cho result.
    result = gbif.match_species("Lagerstroemia indica")
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert result == {
        "usage_key": 123456,
        "scientific_name": "Lagerstroemia indica L.",
        "canonical_name": "Lagerstroemia indica",
        "confidence": 96,
        "match_type": "EXACT",
    }


# Định nghĩa hàm test_gbif_match_none và các bước xử lý của hàm.
def test_gbif_match_none(monkeypatch):
    # Nạp thành phần cần dùng: gbif.
    from app.core import gbif

    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(
        gbif, "_get", lambda url, params=None: _fake_response(200, {"matchType": "NONE"})
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert gbif.match_species("ten loai ao 123") is None


# Định nghĩa hàm test_gbif_fetch_occurrences_parse và các bước xử lý của hàm.
def test_gbif_fetch_occurrences_parse(monkeypatch):
    # Nạp thành phần cần dùng: gbif.
    from app.core import gbif

    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(
        gbif,
        "_get",
        lambda url, params=None: _fake_response(
            200,
            {
                "results": [
                    {
                        "key": 1,
                        "decimalLatitude": 21.03,
                        "decimalLongitude": 105.85,
                        "locality": "Hà Nội",
                        "countryCode": "VN",
                        "eventDate": "2024-01-01",
                    },
                    {"key": 2},  # khong co toa do -> bo qua
                ]
            },
        ),
    )
    # Gán giá trị cho points.
    points = gbif.fetch_occurrences(123456)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert len(points) == 1
    # Gán giá trị cho p.
    p = points[0]
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert p["latitude"] == 21.03
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert p["country_code"] == "VN"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "gbif.org" in p["source_url"]
