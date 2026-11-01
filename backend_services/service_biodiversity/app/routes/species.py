# Microservice Module: species.py
# Cac API endpoint lien quan den viec tra cuu thong tin loai (vi du: nhan species_key
# tu service AI gui sang, sau do tra cuu va tra ve tren bo thong tin chi tiet nhu ten
# tieng Viet, ma sinh thai, noi phan bo, canh bao cho Frontend hien thi).
#
# Du lieu nguon: biodiversity.species + biodiversity.species_occurrences (PostGIS),
# da duoc seed bang scripts/seed_species.py va enrich bang scripts/enrich_species_external.py.

import mimetypes
import os
import uuid
from typing import Any

import psycopg
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.core.config import get_dsn
from app.core.storage import StorageError, get_path

router = APIRouter()

MAX_COORDINATES = int(os.getenv("SPECIES_MAX_COORDINATES", "100"))


# ---------- Data access (de test mock duoc) ----------

def fetch_species(species_key: str) -> dict[str, Any] | None:
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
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
            row = cur.fetchone()
            if row is None:
                return None
            cols = [d[0] for d in cur.description]
            return dict(zip(cols, row))


def fetch_coordinates(species_key: str, limit: int) -> list[dict[str, Any]]:
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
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
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, r)) for r in cur.fetchall()]


def fetch_coordinate_count(species_key: str) -> int:
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT count(*) FROM biodiversity.observations WHERE species_key = %s",
                (species_key,),
            )
            return cur.fetchone()[0]


def media_public_url(species_key: str, media_id: Any) -> str:
    """URL relative den gateway — client/app/admin chi can noi API_BASE vao truoc."""
    return f"/species/{species_key}/media/{media_id}"


def fetch_media(species_key: str) -> list[dict[str, Any]]:
    """Danh sach anh tham chieu cua 1 loai ( moi nhat truoc ) kem image_url de hien thi."""
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT id, alt_text, photographer, license_name, created_at
                   FROM biodiversity.species_media
                   WHERE species_key = %s
                   ORDER BY created_at DESC""",
                (species_key,),
            )
            cols = [d[0] for d in cur.description]
            rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    for row in rows:
        row["id"] = str(row["id"])
        row["image_url"] = media_public_url(species_key, row["id"])
        if row.get("created_at") is not None:
            row["created_at"] = row["created_at"].isoformat()
    return rows


def fetch_map_points(
    bbox: tuple[float, float, float, float] | None,
    center: tuple[float, float, float] | None,  # (lng, lat, radius_m)
    limit: int,
) -> list[dict]:
    """Diem toa do loai tren ban do — loc theo khung (bbox) hoac ban kinh (center)."""
    base_select = """
        SELECT o.latitude, o.longitude, NULL::text as locality, NULL::text as country_code,
               o.observed_at as observed_on, 'observation' as source,
               s.species_key, s.common_name
        FROM biodiversity.observations o
        JOIN biodiversity.species s ON s.species_key = o.species_key
    """
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            if bbox is not None:
                min_lng, min_lat, max_lng, max_lat = bbox
                cur.execute(
                    base_select
                    + """
                    WHERE o.longitude >= %s AND o.latitude >= %s AND o.longitude <= %s AND o.latitude <= %s
                    ORDER BY o.observed_at DESC NULLS LAST
                    LIMIT %s
                    """,
                    (min_lng, min_lat, max_lng, max_lat, limit),
                )
            elif center is not None:
                lng, lat, radius_m = center
                deg = radius_m / 111000.0
                cur.execute(
                    base_select
                    + """
                    WHERE o.longitude BETWEEN %s AND %s AND o.latitude BETWEEN %s AND %s
                    ORDER BY o.observed_at DESC NULLS LAST
                    LIMIT %s
                    """,
                    (lng - deg, lng + deg, lat - deg, lat + deg, limit),
                )
            else:
                cur.execute(
                    base_select
                    + """
                    ORDER BY o.observed_at DESC NULLS LAST
                    LIMIT %s
                    """,
                    (limit,),
                )
            cols = [d[0] for d in cur.description]
            rows = [dict(zip(cols, r)) for r in cur.fetchall()]

    for row in rows:
        if row.get("observed_on") is not None:
            row["observed_on"] = str(row["observed_on"])
    return rows


_PATCH_HINT = "infrastructure/postgres/sql/02_postgis_patch.sql"


def _map_db_error(exc: Exception) -> HTTPException:
    """Loi DB -> HTTP ro nghia: thieu bang/ cot PostGIS -> 503 + huong dan chay patch."""
    msg = str(exc)
    if "does not exist" in msg or "UndefinedColumn" in msg or "UndefinedTable" in msg:
        return HTTPException(
            status_code=503,
            detail=f"DB_CHUA_DU: {msg}. Hay chay {_PATCH_HINT} truoc.",
        )
    return HTTPException(status_code=500, detail=f"DB_LOI: {msg}")


# ---------- Schemas ----------

class SpeciesDetailsResponse(BaseModel):
    species_key: str
    common_name: str | None = None
    scientific_name: str | None = None
    local_name: str | None = None
    color_description: str | None = None
    color_hex: str | None = None
    habitat_description: str | None = None
    distribution_description: str | None = None
    warning_text: str | None = None
    description: str | None = None
    wikipedia_summary: str | None = None
    conservation_status: str | None = None
    coordinates: list[dict]
    coordinate_count: int
    # Anh tham chieu do admin Upload trong Species Catalog (null = chua co anh nao)
    image_url: str | None = None
    media: list[dict] = []


# ---------- Endpoints ----------

@router.get("/species/{species_key}/details", response_model=SpeciesDetailsResponse)
def species_details(species_key: str):
    """Tra ve thong tin day du mot loai + toa do phan tan (tu PostGIS)."""
    species = fetch_species(species_key)
    if species is None:
        raise HTTPException(status_code=404, detail=f"Khong tim thay loai '{species_key}'")

    total = fetch_coordinate_count(species_key)
    coordinates = fetch_coordinates(species_key, min(MAX_COORDINATES, max(total, 1)))
    media = fetch_media(species_key)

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
    limit = min(max(limit, 1), 200)
    base_select = """
        SELECT s.species_key, s.common_name, s.scientific_name,
               to_jsonb(s)->>'color_hex' AS color_hex,
               (SELECT m.id FROM biodiversity.species_media m
                WHERE m.species_key = s.species_key
                ORDER BY m.created_at DESC LIMIT 1) AS cover_media_id
        FROM biodiversity.species s
    """
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            if q:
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
                cur.execute(
                    base_select + " ORDER BY s.common_name LIMIT %s OFFSET %s",
                    (limit, offset),
                )
            cols = [d[0] for d in cur.description]
            items = [dict(zip(cols, r)) for r in cur.fetchall()]

    for item in items:
        cover = item.pop("cover_media_id", None)
        item["image_url"] = media_public_url(item["species_key"], cover) if cover else None
    return {"items": items}


@router.get("/species/{species_key}/media/{media_id}")
def species_media_file(species_key: str, media_id: uuid.UUID):
    """Phuc vu file anh tham chieu (public — app/web client xai chung mot URL)."""
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT object_key FROM biodiversity.species_media WHERE id=%s AND species_key=%s",
                (media_id, species_key),
            )
            row = cur.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Khong tim thay anh '{media_id}'")
    try:
        path = get_path(row[0])
    except StorageError as exc:
        raise HTTPException(status_code=404, detail="File anh khong ton tai") from exc
    if not path.is_file():
        raise HTTPException(status_code=404, detail="File anh khong ton tai")
    media_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return FileResponse(path, media_type=media_type, headers={"Cache-Control": "public, max-age=86400"})


# ---------- Ban do (PostGIS) ----------

def _parse_bbox(raw: str) -> tuple[float, float, float, float]:
    """bbox = "minLng,minLat,maxLng,maxLat"."""
    try:
        parts = [float(p) for p in raw.split(",")]
    except ValueError as exc:
        raise HTTPException(
            status_code=400, detail="BBOX_SAI: can 4 so may tinh, vi du 105.8,20.9,106.0,21.1"
        ) from exc
    if len(parts) != 4:
        raise HTTPException(status_code=400, detail="BBOX_SAI: can dung 4 gia tri")
    min_lng, min_lat, max_lng, max_lat = parts
    if not (-180 <= min_lng < max_lng <= 180 and -90 <= min_lat < max_lat <= 90):
        raise HTTPException(
            status_code=400,
            detail="BBOX_SAI: minLng < maxLng (-180..180) va minLat < maxLat (-90..90)",
        )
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
    if bbox is not None and (lat is not None or lng is not None):
        raise HTTPException(
            status_code=400, detail="CHON_1: dung bbox HOAC lat/lng, khong dung ca hai"
        )

    parsed_bbox = _parse_bbox(bbox) if bbox is not None else None
    center = None
    if lat is not None or lng is not None:
        if lat is None or lng is None:
            raise HTTPException(status_code=400, detail="THIEU: can du ca lat va lng")
        if not (-90 <= lat <= 90 and -180 <= lng <= 180):
            raise HTTPException(status_code=400, detail="TOA_DO_SAI: lat [-90..90], lng [-180..180]")
        if not (0.1 <= radius_km <= 500):
            raise HTTPException(status_code=400, detail="BAN_KINH_SAI: radius_km tu 0.1 den 500")
        center = (lng, lat, radius_km * 1000)

    limit = min(max(limit, 1), 2000)
    try:
        points = fetch_map_points(parsed_bbox, center, limit)
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise _map_db_error(exc) from exc

    return {"points": points, "count": len(points), "limit": limit}
