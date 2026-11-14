"""Species details synchronized between PostgreSQL (Admin Species Catalog) and local species_data.json."""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: json.
import json
# Nạp thành phần cần dùng: os.
import os
# Nạp thành phần cần dùng: time.
import time
# Nạp thành phần cần dùng: lru_cache.
from functools import lru_cache
# Nạp thành phần cần dùng: Path.
from pathlib import Path
# Nạp thành phần cần dùng: Any.
from typing import Any

# Gán giá trị cho SPECIES_DATA_PATH.
SPECIES_DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "species_data.json"

# Gán giá trị cho _db_cache.
_db_cache: dict[str, tuple[float, dict[str, Any]]] = {}
# Gán giá trị cho _DB_CACHE_TTL_SECONDS.
_DB_CACHE_TTL_SECONDS = 15.0
# Gán giá trị cho _db_unreachable_until.
_db_unreachable_until: float = 0.0


@lru_cache(maxsize=1)
def load_species_catalog() -> dict[str, dict[str, Any]]:
    """Load the local static catalog once as baseline and offline fallback."""
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with SPECIES_DATA_PATH.open(encoding="utf-8") as source:
        # Gán giá trị cho raw.
        raw = json.load(source)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not isinstance(raw, dict):
        # Báo lỗi để nơi gọi xử lý.
        raise ValueError("species_data.json must contain an object keyed by species key")
    # Trả kết quả cho nơi gọi hàm.
    return raw


# Định nghĩa hàm _fetch_db_species_details và các bước xử lý của hàm.
def _fetch_db_species_details(species_key: str) -> dict[str, Any] | None:
    """Truy vấn thông tin loài và ảnh mới nhất từ PostgreSQL (biodiversity.species + species_media)
    do Admin quản lý trên trang Species Catalog. Nếu DB chưa bật hoặc đang chạy unit test -> trả về None.
    """
    global _db_unreachable_until
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if os.environ.get("PYTEST_CURRENT_TEST"):
        # Trả kết quả cho nơi gọi hàm.
        return None

    # Gán giá trị cho now.
    now = time.monotonic()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if now < _db_unreachable_until:
        # Trả kết quả cho nơi gọi hàm.
        return None

    # Gán giá trị cho cached.
    cached = _db_cache.get(species_key)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if cached is not None and (now - cached[0]) < _DB_CACHE_TTL_SECONDS:
        # Trả kết quả cho nơi gọi hàm.
        return cached[1]

    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Nạp thành phần cần dùng: psycopg.
        import psycopg
        # Nạp thành phần cần dùng: get_dsn.
        from app.core.config import get_dsn

        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with psycopg.connect(get_dsn(), connect_timeout=1) as conn:
            # Mở tài nguyên trong phạm vi được quản lý tự động.
            with conn.cursor() as cur:
                # Gọi cur.execute để thực hiện bước xử lý.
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
                # Gán giá trị cho row.
                row = cur.fetchone()
                # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
                if row is None:
                    # Trả kết quả cho nơi gọi hàm.
                    return None
                # Gán giá trị cho cols.
                cols = [d[0] for d in cur.description]
                # Gán giá trị cho data.
                data = dict(zip(cols, row))
                # Gán giá trị cho cover_id.
                cover_id = data.pop("cover_media_id", None)
                # Gán giá trị cho data['image_url'].
                data["image_url"] = (
                    f"/species/{species_key}/media/{cover_id}" if cover_id else None
                )
                # Gán giá trị cho _db_cache[species_key].
                _db_cache[species_key] = (now, data)
                # Trả kết quả cho nơi gọi hàm.
                return data
    except Exception:
        # Gán giá trị cho _db_unreachable_until.
        _db_unreachable_until = time.monotonic() + 30.0
        # Trả kết quả cho nơi gọi hàm.
        return None


# Định nghĩa hàm species_details và các bước xử lý của hàm.
def species_details(species_key: str | None) -> dict[str, Any] | None:
    """Kết hợp dữ liệu trực tiếp từ Admin Species Catalog (PostgreSQL) với dữ liệu gốc species_data.json."""
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not species_key:
        # Trả kết quả cho nơi gọi hàm.
        return None
    # Gán giá trị cho key.
    key = str(species_key)
    # Gán giá trị cho record.
    record = load_species_catalog().get(key) or {}
    # Gán giá trị cho db_rec.
    db_rec = _fetch_db_species_details(key) or {}

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not record and not db_rec:
        # Trả kết quả cho nơi gọi hàm.
        return None

    # Gán giá trị cho name.
    name = str(
        db_rec.get("common_name")
        or record.get("ten_loai")
        or key.replace("_", " ").title()
    )
    # Gán giá trị cho scientific_name.
    scientific_name = str(db_rec.get("scientific_name") or record.get("scientific_name") or "")
    # Gán giá trị cho local_name.
    local_name = str(db_rec.get("local_name") or record.get("ten_loai") or name)
    # Gán giá trị cho color.
    color = str(db_rec.get("color_description") or record.get("color") or "")
    # Gán giá trị cho color_hex.
    color_hex = db_rec.get("color_hex") or None
    # Gán giá trị cho habitat.
    habitat = str(db_rec.get("habitat_description") or record.get("habitat") or "")
    # Gán giá trị cho distribution.
    distribution = str(
        db_rec.get("distribution_description") or record.get("location") or ""
    )
    # Gán giá trị cho warning.
    warning = str(db_rec.get("warning_text") or record.get("warning") or "")
    # Gán giá trị cho description.
    description = str(db_rec.get("description") or record.get("description") or "")
    # Gán giá trị cho conservation_status.
    conservation_status = str(db_rec.get("conservation_status") or "")
    # Gán giá trị cho image_url.
    image_url = db_rec.get("image_url") or None

    # Trả kết quả cho nơi gọi hàm.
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


# Định nghĩa hàm enrich_predictions và các bước xử lý của hàm.
def enrich_predictions(predictions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Attach synchronized Species Catalog facts to each similarity result."""
    # Gán giá trị cho enriched.
    enriched = []
    # Duyệt lần lượt các phần tử qua prediction.
    for prediction in predictions:
        # Gán giá trị cho key.
        key = str(prediction.get("species_key") or prediction.get("speciesKey") or "")
        # Gọi enriched.append để thực hiện bước xử lý.
        enriched.append(
            {
                "speciesKey": key,
                "species_key": key,
                "similarity": float(prediction.get("similarity", 0.0)),
                "species": species_details(key),
            }
        )
    # Trả kết quả cho nơi gọi hàm.
    return enriched
