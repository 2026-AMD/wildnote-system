# Microservice Module: species.py
# Cac API endpoint lien quan den viec tra cuu thong tin loai (vi du: nhan species_key
# tu service AI gui sang, sau do tra cuu va tra ve tren bo thong tin chi tiet nhu ten
# tieng Viet, ma sinh thai, noi phan bo, canh bao cho Frontend hien thi).
#
# Du lieu nguon: biodiversity.species + biodiversity.species_occurrences (PostGIS),
# da duoc seed bang scripts/seed_species.py va enrich bang scripts/enrich_species_external.py.

import os
from typing import Any

import psycopg
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.core.config import get_dsn

router = APIRouter()

MAX_COORDINATES = int(os.getenv("SPECIES_MAX_COORDINATES", "100"))


# ---------- Data access (de test mock duoc) ----------

def fetch_species(species_key: str) -> dict[str, Any] | None:
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT species_key, common_name, scientific_name, local_name,
                       color_description, habitat_description, distribution_description,
                       warning_text, description, conservation_status,
                       wikipedia_summary, created_at, updated_at
                FROM biodiversity.species
                WHERE species_key = %s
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
                SELECT latitude, longitude, locality, country_code,
                       observed_on, source
                FROM biodiversity.species_occurrences
                WHERE species_key = %s
                ORDER BY observed_on DESC NULLS LAST, created_at DESC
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
                "SELECT count(*) FROM biodiversity.species_occurrences WHERE species_key = %s",
                (species_key,),
            )
            return cur.fetchone()[0]


def fetch_map_points(
    bbox: tuple[float, float, float, float] | None,
    center: tuple[float, float, float] | None,  # (lng, lat, radius_m)
    limit: int,
) -> list[dict]:
    """Diem toa do loai tren ban do — loc theo khung (bbox) hoac ban kinh (center)."""
    base_select = """
        SELECT o.latitude, o.longitude, o.locality, o.country_code,
               o.observed_on, o.source,
               s.species_key, s.common_name
        FROM biodiversity.species_occurrences o
        JOIN biodiversity.species s ON s.species_key = o.species_key
    """
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            if bbox is not None:
                min_lng, min_lat, max_lng, max_lat = bbox
                cur.execute(
                    base_select
                    + """
                    WHERE o.geom::geometry && ST_MakeEnvelope(%s, %s, %s, %s, 4326)
                    ORDER BY o.observed_on DESC NULLS LAST
                    LIMIT %s
                    """,
                    (min_lng, min_lat, max_lng, max_lat, limit),
                )
            elif center is not None:
                lng, lat, radius_m = center
                cur.execute(
                    base_select
                    + """
                    WHERE ST_DWithin(
                        o.geom,
                        ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography,
                        %s
                    )
                    ORDER BY o.observed_on DESC NULLS LAST
                    LIMIT %s
                    """,
                    (lng, lat, radius_m, limit),
                )
            else:
                cur.execute(
                    base_select
                    + """
                    ORDER BY o.observed_on DESC NULLS LAST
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
    habitat_description: str | None = None
    distribution_description: str | None = None
    warning_text: str | None = None
    description: str | None = None
    wikipedia_summary: str | None = None
    conservation_status: str | None = None
    coordinates: list[dict]
    coordinate_count: int


# ---------- Endpoints ----------

@router.get("/species/{species_key}/details", response_model=SpeciesDetailsResponse)
def species_details(species_key: str):
    """Tra ve thong tin day du mot loai + toa do phan tan (tu PostGIS)."""
    species = fetch_species(species_key)
    if species is None:
        raise HTTPException(status_code=404, detail=f"Khong tim thay loai '{species_key}'")

    total = fetch_coordinate_count(species_key)
    coordinates = fetch_coordinates(species_key, min(MAX_COORDINATES, max(total, 1)))

    return SpeciesDetailsResponse(
        species_key=species["species_key"],
        common_name=species["common_name"],
        scientific_name=species["scientific_name"],
        local_name=species["local_name"],
        color_description=species["color_description"],
        habitat_description=species["habitat_description"],
        distribution_description=species["distribution_description"],
        warning_text=species["warning_text"],
        description=species["description"],
        wikipedia_summary=species["wikipedia_summary"],
        conservation_status=species["conservation_status"],
        coordinates=coordinates,
        coordinate_count=total,
    )


@router.get("/species")
def list_species(limit: int = 50, offset: int = 0, q: str | None = None):
    """Danh sach loai (phan trang don gian, tim kiem theo ten)."""
    limit = min(max(limit, 1), 200)
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            if q:
                cur.execute(
                    """
                    SELECT species_key, common_name, scientific_name
                    FROM biodiversity.species
                    WHERE common_name ILIKE %s OR scientific_name ILIKE %s
                    ORDER BY common_name
                    LIMIT %s OFFSET %s
                    """,
                    (f"%{q}%", f"%{q}%", limit, offset),
                )
            else:
                cur.execute(
                    """
                    SELECT species_key, common_name, scientific_name
                    FROM biodiversity.species
                    ORDER BY common_name
                    LIMIT %s OFFSET %s
                    """,
                    (limit, offset),
                )
            cols = [d[0] for d in cur.description]
            return {"items": [dict(zip(cols, r)) for r in cur.fetchall()]}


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
