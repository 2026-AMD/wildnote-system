# tests/test_species_details.py
# Test endpoint GET /species/{key}/details — MOCK data-access (khong ghi/ doc DB that).

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import app  # noqa: E402
from app.routes.admin_mod import SpeciesCreateRequest, SpeciesUpdateRequest  # noqa: E402
from app.routes import species as m  # noqa: E402

client = TestClient(app)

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


def test_species_details_success(monkeypatch):
    monkeypatch.setattr(m, "fetch_species", lambda key: dict(FAKE_SPECIES))
    monkeypatch.setattr(m, "fetch_coordinates", lambda key, limit: list(FAKE_COORDS))
    monkeypatch.setattr(m, "fetch_coordinate_count", lambda key: 2)
    monkeypatch.setattr(m, "fetch_media", lambda key: [])

    resp = client.get("/species/crepe_myrtle/details")

    assert resp.status_code == 200
    body = resp.json()
    assert body["species_key"] == "crepe_myrtle"
    assert body["scientific_name"] == "Lagerstroemia indica"
    assert body["color_hex"] == "#F4A7C3"
    assert body["wikipedia_summary"]
    assert body["coordinate_count"] == 2
    assert len(body["coordinates"]) == 2
    assert body["coordinates"][0]["country_code"] == "VN"
    assert body["image_url"] is None  # chua upload anh nao
    assert body["media"] == []
    # khong bao gio tra password_hash/ internal fields
    assert "password" not in str(body).lower()


def test_species_details_404(monkeypatch):
    monkeypatch.setattr(m, "fetch_species", lambda key: None)

    resp = client.get("/species/khong-ton-tai/details")

    assert resp.status_code == 404
    assert "khong-ton-tai" in resp.json()["detail"]


def test_species_details_no_coordinates(monkeypatch):
    fake = dict(FAKE_SPECIES)
    monkeypatch.setattr(m, "fetch_species", lambda key: fake)
    monkeypatch.setattr(m, "fetch_coordinates", lambda key, limit: [])
    monkeypatch.setattr(m, "fetch_coordinate_count", lambda key: 0)
    monkeypatch.setattr(m, "fetch_media", lambda key: [])

    resp = client.get("/species/crepe_myrtle/details")

    assert resp.status_code == 200
    body = resp.json()
    assert body["coordinates"] == []
    assert body["coordinate_count"] == 0


def test_species_color_is_validated_for_admin_writes():
    created = SpeciesCreateRequest(
        speciesKey="colored_species",
        commonName="Colored species",
        colorHex="#a1B2c3",
    )
    updated = SpeciesUpdateRequest(colorHex="#A1B2C3")

    assert created.colorHex == "#a1B2c3"
    assert updated.colorHex == "#A1B2C3"

    with pytest.raises(ValueError):
        SpeciesUpdateRequest(colorHex="green")


def test_species_details_with_uploaded_media(monkeypatch):
    """Anh admin upload phai len details voi image_url (truong client app lay ra)."""
    fake = dict(FAKE_SPECIES)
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
    monkeypatch.setattr(m, "fetch_species", lambda key: fake)
    monkeypatch.setattr(m, "fetch_coordinates", lambda key, limit: [])
    monkeypatch.setattr(m, "fetch_coordinate_count", lambda key: 0)
    monkeypatch.setattr(m, "fetch_media", lambda key: list(media))

    resp = client.get("/species/crepe_myrtle/details")

    assert resp.status_code == 200
    body = resp.json()
    assert body["image_url"] == media[0]["image_url"]
    assert body["media"][0]["alt_text"] == "Hoa tường vi"


# ---------- Wikipedia / GBIF parse (mock HTTP) ----------

def _fake_response(status_code=200, json_data=None):
    import types

    resp = types.SimpleNamespace()
    resp.status_code = status_code
    resp.json = lambda: json_data or {}
    return resp


def test_wikipedia_summary_vi(monkeypatch):
    from app.core import wikipedia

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
    result = wikipedia.get_summary("Lagerstroemia")
    assert result is not None
    assert result["lang"] == "vi"
    assert "Bằng lăng" in result["extract"]


def test_wikipedia_summary_fallback_en(monkeypatch):
    from app.core import wikipedia

    calls = []

    def fake_get(url, params=None):
        calls.append(url)
        if "vi." in url:
            return _fake_response(404)
        return _fake_response(
            200, {"title": "Lagerstroemia", "extract": "A genus of flowering plants."}
        )

    monkeypatch.setattr(wikipedia, "_get", fake_get)
    result = wikipedia.get_summary("Lagerstroemia")
    assert result is not None
    assert result["lang"] == "en"
    assert len(calls) == 2  # vi truoc, en sau


def test_gbif_match_species(monkeypatch):
    from app.core import gbif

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
    result = gbif.match_species("Lagerstroemia indica")
    assert result == {
        "usage_key": 123456,
        "scientific_name": "Lagerstroemia indica L.",
        "canonical_name": "Lagerstroemia indica",
        "confidence": 96,
        "match_type": "EXACT",
    }


def test_gbif_match_none(monkeypatch):
    from app.core import gbif

    monkeypatch.setattr(
        gbif, "_get", lambda url, params=None: _fake_response(200, {"matchType": "NONE"})
    )
    assert gbif.match_species("ten loai ao 123") is None


def test_gbif_fetch_occurrences_parse(monkeypatch):
    from app.core import gbif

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
    points = gbif.fetch_occurrences(123456)
    assert len(points) == 1
    p = points[0]
    assert p["latitude"] == 21.03
    assert p["country_code"] == "VN"
    assert "gbif.org" in p["source_url"]
