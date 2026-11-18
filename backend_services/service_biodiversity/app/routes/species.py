# Microservice Module: species.py
# Cac API endpoint lien quan den viec tra cuu thong tin loai (vi du: nhan species_key
# tu service AI gui sang, sau do tra cuu va tra ve tren bo thong tin chi tiet nhu ten
# tieng Viet, ma sinh thai, noi phan bo, canh bao cho Frontend hien thi).
#
# Du lieu nguon: biodiversity.species + biodiversity.species_occurrences (PostGIS),
# da duoc seed bang scripts/seed_species.py va enrich bang scripts/enrich_species_external.py.

# Nạp thành phần cần dùng: mimetypes.
import mimetypes
# Nạp thành phần cần dùng: os.
import os
# Nạp thành phần cần dùng: uuid.
import uuid
# Nạp thành phần cần dùng: Any.
from typing import Any

# Nạp thành phần cần dùng: psycopg.
import psycopg
# Nạp thành phần cần dùng: APIRouter, HTTPException.
from fastapi import APIRouter, HTTPException
# Nạp thành phần cần dùng: FileResponse.
from fastapi.responses import FileResponse
# Nạp thành phần cần dùng: BaseModel.
from pydantic import BaseModel

# Nạp thành phần cần dùng: get_dsn.
from app.core.config import get_dsn
# Nạp thành phần cần dùng: StorageError, get_path.
from app.core.storage import StorageError, get_path

# Gán giá trị cho router.
router = APIRouter()

# Gán giá trị cho MAX_COORDINATES.
MAX_COORDINATES = int(os.getenv("SPECIES_MAX_COORDINATES", "100"))


# ---------- Data access (de test mock duoc) ----------

# Định nghĩa hàm fetch_species và các bước xử lý của hàm.
def fetch_species(species_key: str) -> dict[str, Any] | None:
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with conn.cursor() as cur:
            # Gọi cur.execute để thực hiện bước xử lý.
            cur.execute(
                """
                SELECT s.species_key, s.common_name, s.scientific_name, s.local_name,
                       s.color_description, to_jsonb(s)->>'color_hex' AS color_hex,
                       s.habitat_description, s.distribution_description,
                       s.warning_text, s.description, s.conservation_status,
                       NULL::text AS wikipedia_summary, created_at, updated_at
                FROM biodiversity.species AS s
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
            # Trả kết quả cho nơi gọi hàm.
            return dict(zip(cols, row))


# Định nghĩa hàm fetch_coordinates và các bước xử lý của hàm.
def fetch_coordinates(species_key: str, limit: int) -> list[dict[str, Any]]:
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with conn.cursor() as cur:
            # Gọi cur.execute để thực hiện bước xử lý.
            cur.execute(
                """
                SELECT latitude, longitude, NULL::text as locality, NULL::text as country_code,
                       observed_at as observed_on, 'observation' as source
                FROM biodiversity.observations
                WHERE species_key = %s
                ORDER BY observed_at DESC NULLS LAST, created_at DESC
                LIMIT %s
                """,
                (species_key, limit),
            )
            # Gán giá trị cho cols.
            cols = [d[0] for d in cur.description]
            # Trả kết quả cho nơi gọi hàm.
            return [dict(zip(cols, r)) for r in cur.fetchall()]


# Định nghĩa hàm fetch_coordinate_count và các bước xử lý của hàm.
def fetch_coordinate_count(species_key: str) -> int:
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with conn.cursor() as cur:
            # Gọi cur.execute để thực hiện bước xử lý.
            cur.execute(
                "SELECT count(*) FROM biodiversity.observations WHERE species_key = %s",
                (species_key,),
            )
            # Trả kết quả cho nơi gọi hàm.
            return cur.fetchone()[0]


# Định nghĩa hàm media_public_url và các bước xử lý của hàm.
def media_public_url(species_key: str, media_id: Any) -> str:
    """URL relative den gateway — client/app/admin chi can noi API_BASE vao truoc."""
    # Trả kết quả cho nơi gọi hàm.
    return f"/species/{species_key}/media/{media_id}"


# Định nghĩa hàm fetch_media và các bước xử lý của hàm.
def fetch_media(species_key: str) -> list[dict[str, Any]]:
    """Danh sach anh tham chieu cua 1 loai ( moi nhat truoc ) kem image_url de hien thi."""
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with conn.cursor() as cur:
            # Gọi cur.execute để thực hiện bước xử lý.
            cur.execute(
                """SELECT id, alt_text, photographer, license_name, created_at
                   FROM biodiversity.species_media
                   WHERE species_key = %s
                   ORDER BY created_at DESC""",
                (species_key,),
            )
            # Gán giá trị cho cols.
            cols = [d[0] for d in cur.description]
            # Gán giá trị cho rows.
            rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    # Duyệt lần lượt các phần tử qua row.
    for row in rows:
        # Gán giá trị cho row['id'].
        row["id"] = str(row["id"])
        # Gán giá trị cho row['image_url'].
        row["image_url"] = media_public_url(species_key, row["id"])
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if row.get("created_at") is not None:
            # Gán giá trị cho row['created_at'].
            row["created_at"] = row["created_at"].isoformat()
    # Trả kết quả cho nơi gọi hàm.
    return rows


# Định nghĩa hàm fetch_map_points và các bước xử lý của hàm.
def fetch_map_points(
    bbox: tuple[float, float, float, float] | None,
    center: tuple[float, float, float] | None,  # (lng, lat, radius_m)
    limit: int,
) -> list[dict]:
    """Diem toa do loai tren ban do — loc theo khung (bbox) hoac ban kinh (center)."""
    # Gán giá trị cho base_select.
    base_select = """
        SELECT o.latitude, o.longitude, NULL::text as locality, NULL::text as country_code,
               o.observed_at as observed_on, 'observation' as source,
               s.species_key, s.common_name
        FROM biodiversity.observations o
        JOIN biodiversity.species s ON s.species_key = o.species_key
    """
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with conn.cursor() as cur:
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if bbox is not None:
                # Gán giá trị cho (min_lng, min_lat, max_lng, max_lat).
                min_lng, min_lat, max_lng, max_lat = bbox
                # Gọi cur.execute để thực hiện bước xử lý.
                cur.execute(
                    base_select
                    + """
                    WHERE o.status = 'approved' AND o.visibility = 'public'
                      AND o.longitude >= %s AND o.latitude >= %s AND o.longitude <= %s AND o.latitude <= %s
                    ORDER BY o.observed_at DESC NULLS LAST
                    LIMIT %s
                    """,
                    (min_lng, min_lat, max_lng, max_lat, limit),
                )
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            elif center is not None:
                # Gán giá trị cho (lng, lat, radius_m).
                lng, lat, radius_m = center
                # Gán giá trị cho deg.
                deg = radius_m / 111000.0
                # Gọi cur.execute để thực hiện bước xử lý.
                cur.execute(
                    base_select
                    + """
                    WHERE o.status = 'approved' AND o.visibility = 'public'
                      AND o.longitude BETWEEN %s AND %s AND o.latitude BETWEEN %s AND %s
                    ORDER BY o.observed_at DESC NULLS LAST
                    LIMIT %s
                    """,
                    (lng - deg, lng + deg, lat - deg, lat + deg, limit),
                )
            else:
                # Gọi cur.execute để thực hiện bước xử lý.
                cur.execute(
                    base_select
                    + """
                    WHERE o.status = 'approved' AND o.visibility = 'public'
                    ORDER BY o.observed_at DESC NULLS LAST
                    LIMIT %s
                    """,
                    (limit,),
                )
            # Gán giá trị cho cols.
            cols = [d[0] for d in cur.description]
            # Gán giá trị cho rows.
            rows = [dict(zip(cols, r)) for r in cur.fetchall()]

    # Duyệt lần lượt các phần tử qua row.
    for row in rows:
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if row.get("observed_on") is not None:
            # Gán giá trị cho row['observed_on'].
            row["observed_on"] = str(row["observed_on"])
    # Trả kết quả cho nơi gọi hàm.
    return rows


# Gán giá trị cho _PATCH_HINT.
_PATCH_HINT = "infrastructure/postgres/sql/02_postgis_patch.sql"


# Định nghĩa hàm _map_db_error và các bước xử lý của hàm.
def _map_db_error(exc: Exception) -> HTTPException:
    """Loi DB -> HTTP ro nghia: thieu bang/ cot PostGIS -> 503 + huong dan chay patch."""
    # Gán giá trị cho msg.
    msg = str(exc)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if "does not exist" in msg or "UndefinedColumn" in msg or "UndefinedTable" in msg:
        # Trả kết quả cho nơi gọi hàm.
        return HTTPException(
            status_code=503,
            detail=f"DB_CHUA_DU: {msg}. Hay chay {_PATCH_HINT} truoc.",
        )
    # Trả kết quả cho nơi gọi hàm.
    return HTTPException(status_code=500, detail=f"DB_LOI: {msg}")


# ---------- Schemas ----------

# Định nghĩa lớp SpeciesDetailsResponse để nhóm dữ liệu và hành vi liên quan.
class SpeciesDetailsResponse(BaseModel):
    # Gán giá trị cho species_key.
    species_key: str
    # Gán giá trị cho common_name.
    common_name: str | None = None
    # Gán giá trị cho scientific_name.
    scientific_name: str | None = None
    # Gán giá trị cho local_name.
    local_name: str | None = None
    # Gán giá trị cho color_description.
    color_description: str | None = None
    # Gán giá trị cho color_hex.
    color_hex: str | None = None
    # Gán giá trị cho habitat_description.
    habitat_description: str | None = None
    # Gán giá trị cho distribution_description.
    distribution_description: str | None = None
    # Gán giá trị cho warning_text.
    warning_text: str | None = None
    # Gán giá trị cho description.
    description: str | None = None
    # Gán giá trị cho wikipedia_summary.
    wikipedia_summary: str | None = None
    # Gán giá trị cho conservation_status.
    conservation_status: str | None = None
    # Gán giá trị cho coordinates.
    coordinates: list[dict]
    # Gán giá trị cho coordinate_count.
    coordinate_count: int
    # Anh tham chieu do admin Upload trong Species Catalog (null = chua co anh nao)
    image_url: str | None = None
    # Gán giá trị cho media.
    media: list[dict] = []


# ---------- Endpoints ----------

@router.get("/species/{species_key}/details", response_model=SpeciesDetailsResponse)
def species_details(species_key: str):
    """Tra ve thong tin day du mot loai + toa do phan tan (tu PostGIS)."""
    # Gán giá trị cho species.
    species = fetch_species(species_key)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if species is None:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=404, detail=f"Khong tim thay loai '{species_key}'")

    # Gán giá trị cho total.
    total = fetch_coordinate_count(species_key)
    # Gán giá trị cho coordinates.
    coordinates = fetch_coordinates(species_key, min(MAX_COORDINATES, max(total, 1)))
    # Gán giá trị cho media.
    media = fetch_media(species_key)

    # Trả kết quả cho nơi gọi hàm.
    return SpeciesDetailsResponse(
        species_key=species["species_key"],
        common_name=species["common_name"],
        scientific_name=species["scientific_name"],
        local_name=species["local_name"],
        color_description=species["color_description"],
        color_hex=species["color_hex"],
        habitat_description=species["habitat_description"],
        distribution_description=species["distribution_description"],
        warning_text=species["warning_text"],
        description=species["description"],
        wikipedia_summary=species["wikipedia_summary"],
        conservation_status=species["conservation_status"],
        coordinates=coordinates,
        coordinate_count=total,
        image_url=media[0]["image_url"] if media else None,
        media=media,
    )


@router.get("/species")
def list_species(limit: int = 50, offset: int = 0, q: str | None = None):
    """Danh sach loai (phan trang don gian, tim kiem theo ten) + image_url anh dai dien."""
    # Gán giá trị cho limit.
    limit = min(max(limit, 1), 200)
    # Gán giá trị cho base_select.
    base_select = """
        SELECT s.species_key, s.common_name, s.scientific_name,
               to_jsonb(s)->>'color_hex' AS color_hex,
               (SELECT m.id FROM biodiversity.species_media m
                WHERE m.species_key = s.species_key
                ORDER BY m.created_at DESC LIMIT 1) AS cover_media_id
        FROM biodiversity.species s
    """
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with conn.cursor() as cur:
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if q:
                # Gọi cur.execute để thực hiện bước xử lý.
                cur.execute(
                    base_select
                    + """
                    WHERE s.common_name ILIKE %s OR s.scientific_name ILIKE %s
                    ORDER BY s.common_name
                    LIMIT %s OFFSET %s
                    """,
                    (f"%{q}%", f"%{q}%", limit, offset),
                )
            else:
                # Gọi cur.execute để thực hiện bước xử lý.
                cur.execute(
                    base_select + " ORDER BY s.common_name LIMIT %s OFFSET %s",
                    (limit, offset),
                )
            # Gán giá trị cho cols.
            cols = [d[0] for d in cur.description]
            # Gán giá trị cho items.
            items = [dict(zip(cols, r)) for r in cur.fetchall()]

    # Duyệt lần lượt các phần tử qua item.
    for item in items:
        # Gán giá trị cho cover.
        cover = item.pop("cover_media_id", None)
        # Gán giá trị cho item['image_url'].
        item["image_url"] = media_public_url(item["species_key"], cover) if cover else None
    # Trả kết quả cho nơi gọi hàm.
    return {"items": items}


@router.get("/species/{species_key}/media/{media_id}")
def species_media_file(species_key: str, media_id: uuid.UUID):
    """Phuc vu file anh tham chieu (public — app/web client xai chung mot URL)."""
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with conn.cursor() as cur:
            # Gọi cur.execute để thực hiện bước xử lý.
            cur.execute(
                "SELECT object_key FROM biodiversity.species_media WHERE id=%s AND species_key=%s",
                (media_id, species_key),
            )
            # Gán giá trị cho row.
            row = cur.fetchone()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if row is None:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=404, detail=f"Khong tim thay anh '{media_id}'")
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho path.
        path = get_path(row[0])
    except StorageError as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=404, detail="File anh khong ton tai") from exc
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not path.is_file():
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=404, detail="File anh khong ton tai")
    # Gán giá trị cho media_type.
    media_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    # Trả kết quả cho nơi gọi hàm.
    return FileResponse(path, media_type=media_type, headers={"Cache-Control": "public, max-age=86400"})


# ---------- Ban do (PostGIS) ----------

# Định nghĩa hàm _parse_bbox và các bước xử lý của hàm.
def _parse_bbox(raw: str) -> tuple[float, float, float, float]:
    """bbox = "minLng,minLat,maxLng,maxLat"."""
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho parts.
        parts = [float(p) for p in raw.split(",")]
    except ValueError as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(
            status_code=400, detail="BBOX_SAI: can 4 so may tinh, vi du 105.8,20.9,106.0,21.1"
        ) from exc
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if len(parts) != 4:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=400, detail="BBOX_SAI: can dung 4 gia tri")
    # Gán giá trị cho (min_lng, min_lat, max_lng, max_lat).
    min_lng, min_lat, max_lng, max_lat = parts
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not (-180 <= min_lng < max_lng <= 180 and -90 <= min_lat < max_lat <= 90):
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(
            status_code=400,
            detail="BBOX_SAI: minLng < maxLng (-180..180) va minLat < maxLat (-90..90)",
        )
    # Trả kết quả cho nơi gọi hàm.
    return min_lng, min_lat, max_lng, max_lat


@router.get("/species/map/points")
def species_map_points(
    bbox: str | None = None,
    lat: float | None = None,
    lng: float | None = None,
    radius_km: float = 10.0,
    limit: int = 500,
):
    """Diem loai tren ban do.

    - Loc theo khung: ?bbox=minLng,minLat,maxLng,maxLat
    - Loc theo ban kinh: ?lat=21.0&lng=105.8&radius_km=10
    - Khong truyen gi: toan bo diem (toi da limit).
    """
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if bbox is not None and (lat is not None or lng is not None):
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(
            status_code=400, detail="CHON_1: dung bbox HOAC lat/lng, khong dung ca hai"
        )

    # Gán giá trị cho parsed_bbox.
    parsed_bbox = _parse_bbox(bbox) if bbox is not None else None
    # Gán giá trị cho center.
    center = None
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if lat is not None or lng is not None:
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if lat is None or lng is None:
            # Báo lỗi để nơi gọi xử lý.
            raise HTTPException(status_code=400, detail="THIEU: can du ca lat va lng")
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if not (-90 <= lat <= 90 and -180 <= lng <= 180):
            # Báo lỗi để nơi gọi xử lý.
            raise HTTPException(status_code=400, detail="TOA_DO_SAI: lat [-90..90], lng [-180..180]")
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if not (0.1 <= radius_km <= 500):
            # Báo lỗi để nơi gọi xử lý.
            raise HTTPException(status_code=400, detail="BAN_KINH_SAI: radius_km tu 0.1 den 500")
        # Gán giá trị cho center.
        center = (lng, lat, radius_km * 1000)

    # Gán giá trị cho limit.
    limit = min(max(limit, 1), 2000)
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho points.
        points = fetch_map_points(parsed_bbox, center, limit)
    except HTTPException:
        # Báo lỗi để nơi gọi xử lý.
        raise
    except Exception as exc:  # noqa: BLE001
        # Báo lỗi để nơi gọi xử lý.
        raise _map_db_error(exc) from exc

    # Trả kết quả cho nơi gọi hàm.
    return {"points": points, "count": len(points), "limit": limit}
