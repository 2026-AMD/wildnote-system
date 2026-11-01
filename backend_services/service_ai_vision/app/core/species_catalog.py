"""Species details synchronized between PostgreSQL (Admin Species Catalog) and local species_data.json."""
from __future__ import annotations

import json
import os
import time
from functools import lru_cache
from pathlib import Path
from typing import Any

SPECIES_DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "species_data.json"

_db_cache: dict[str, tuple[float, dict[str, Any]]] = {}
_DB_CACHE_TTL_SECONDS = 15.0
_db_unreachable_until: float = 0.0


@lru_cache(maxsize=1)
def load_species_catalog() -> dict[str, dict[str, Any]]:
    """Load the local static catalog once as baseline and offline fallback."""
    with SPECIES_DATA_PATH.open(encoding="utf-8") as source:
        raw = json.load(source)
    if not isinstance(raw, dict):
        raise ValueError("species_data.json must contain an object keyed by species key")
    return raw


def _fetch_db_species_details(species_key: str) -> dict[str, Any] | None:
    """Truy vấn thông tin loài và ảnh mới nhất từ PostgreSQL (biodiversity.species + species_media)
    do Admin quản lý trên trang Species Catalog. Nếu DB chưa bật hoặc đang chạy unit test -> trả về None.
    """
    global _db_unreachable_until
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return None

    now = time.monotonic()
    if now < _db_unreachable_until:
        return None

    cached = _db_cache.get(species_key)
    if cached is not None and (now - cached[0]) < _DB_CACHE_TTL_SECONDS:
        return cached[1]

    try:
        import psycopg
        from app.core.config import get_dsn

        with psycopg.connect(get_dsn(), connect_timeout=1) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT s.species_key,
                           s.common_name,
                           s.scientific_name,
                           s.local_name,
                           s.color_description,
                           to_jsonb(s)->>'color_hex' AS color_hex,
                           s.habitat_description,
                           s.distribution_description,
                           s.warning_text,
                           s.description,
                           s.conservation_status,
                           (SELECT m.id
                              FROM biodiversity.species_media m
                             WHERE m.species_key = s.species_key
                             ORDER BY m.created_at DESC
                             LIMIT 1) AS cover_media_id
                    FROM biodiversity.species s
                    WHERE s.species_key = %s
                    """,
                    (species_key,),
                )
                row = cur.fetchone()
                if row is None:
                    return None
                cols = [d[0] for d in cur.description]
                data = dict(zip(cols, row))
                cover_id = data.pop("cover_media_id", None)
                data["image_url"] = (
                    f"/species/{species_key}/media/{cover_id}" if cover_id else None
                )
                _db_cache[species_key] = (now, data)
                return data
    except Exception:
        _db_unreachable_until = time.monotonic() + 30.0
        return None


def species_details(species_key: str | None) -> dict[str, Any] | None:
    """Kết hợp dữ liệu trực tiếp từ Admin Species Catalog (PostgreSQL) với dữ liệu gốc species_data.json."""
    if not species_key:
        return None
    key = str(species_key)
    record = load_species_catalog().get(key) or {}
    db_rec = _fetch_db_species_details(key) or {}

    if not record and not db_rec:
        return None

    name = str(
        db_rec.get("common_name")
        or record.get("ten_loai")
        or key.replace("_", " ").title()
    )
    scientific_name = str(db_rec.get("scientific_name") or record.get("scientific_name") or "")
    local_name = str(db_rec.get("local_name") or record.get("ten_loai") or name)
    color = str(db_rec.get("color_description") or record.get("color") or "")
    color_hex = db_rec.get("color_hex") or None
    habitat = str(db_rec.get("habitat_description") or record.get("habitat") or "")
    distribution = str(
        db_rec.get("distribution_description") or record.get("location") or ""
    )
    warning = str(db_rec.get("warning_text") or record.get("warning") or "")
    description = str(db_rec.get("description") or record.get("description") or "")
    conservation_status = str(db_rec.get("conservation_status") or "")
    image_url = db_rec.get("image_url") or None

    return {
        "speciesKey": str(record.get("species_id") or db_rec.get("species_key") or key),
        "name": name,
        "scientificName": scientific_name,
        "localName": local_name,
        "color": color,
        "colorHex": color_hex,
        "habitat": habitat,
        "distribution": distribution,
        "warning": warning,
        "description": description,
        "conservationStatus": conservation_status,
        "imageUrl": image_url,
    }


def enrich_predictions(predictions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Attach synchronized Species Catalog facts to each similarity result."""
    enriched = []
    for prediction in predictions:
        key = str(prediction.get("species_key") or prediction.get("speciesKey") or "")
        enriched.append(
            {
                "speciesKey": key,
                "species_key": key,
                "similarity": float(prediction.get("similarity", 0.0)),
                "species": species_details(key),
            }
        )
    return enriched
