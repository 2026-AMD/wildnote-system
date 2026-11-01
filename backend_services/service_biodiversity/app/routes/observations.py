# Microservice Module: observations.py
# API ghi nhat ky quan sat (luu vao journal):
#   - POST /observations           : tao 1 observation (luu Species tu App)
#   - GET  /observations/mine      : lich su nhat ky cua 1 user
# Du lieu vao biodiversity.observations; sau khi chay 02_postgis_patch.sql
# thi cot geom se tu dong dien tu latitude/longitude boi trigger.
# NOTE: chua xac thuc JWT (buoc 4) — user_id gui tu client.

import uuid
from datetime import datetime
from typing import Any

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query
from app.core.authentication import current_principal
from pydantic import BaseModel

from app.core.config import get_dsn

router = APIRouter()


class CreateObservationRequest(BaseModel):
    user_id: uuid.UUID | None = None
    species_key: str
    latitude: float
    longitude: float
    observed_at: datetime | None = None
    notes: str | None = None
    scan_id: uuid.UUID | None = None
    visibility: str = "public"


# ---------- Data access (de test mock duoc) ----------

def species_exists(species_key: str) -> bool:
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM biodiversity.species WHERE species_key = %s",
                (species_key,),
            )
            return cur.fetchone() is not None


def create_observation(payload: dict[str, Any]) -> dict[str, Any]:
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO biodiversity.observations
                    (user_id, species_key, scan_id, latitude, longitude,
                     observed_at, notes, visibility)
                VALUES (%s, %s, %s, %s, %s,
                        COALESCE(%s, now()), %s, %s)
                RETURNING id, user_id, species_key, scan_id, latitude, longitude,
                          observed_at, notes, visibility, status, created_at
                """,
                (
                    payload["user_id"],
                    payload["species_key"],
                    payload.get("scan_id"),
                    payload["latitude"],
                    payload["longitude"],
                    payload.get("observed_at"),
                    payload.get("notes"),
                    payload["visibility"],
                ),
            )
            cols = [d[0] for d in cur.description]
            return dict(zip(cols, cur.fetchone()))


def fetch_user_observations(
    user_id: uuid.UUID, limit: int, offset: int
) -> list[dict[str, Any]]:
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT o.id, o.user_id, o.species_key, s.common_name, o.scan_id,
                       o.latitude, o.longitude, o.observed_at, o.notes,
                       o.visibility, o.status, o.created_at
                FROM biodiversity.observations o
                LEFT JOIN biodiversity.species s ON s.species_key = o.species_key
                WHERE o.user_id = %s
                ORDER BY o.created_at DESC
                LIMIT %s OFFSET %s
                """,
                (user_id, limit, offset),
            )
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, r)) for r in cur.fetchall()]


def _db_error(exc: Exception) -> HTTPException:
    msg = str(exc)
    if "does not exist" in msg:
        return HTTPException(
            status_code=503,
            detail=(
                f"DB_CHUA_DU: {msg}. "
                "Kiem tra da chay infrastructure/postgres/sql/01_create_schema_v1_2.sql chua."
            ),
        )
    return HTTPException(status_code=500, detail=f"DB_LOI: {msg}")


def _serialize(row: dict[str, Any]) -> dict[str, Any]:
    row["id"] = str(row["id"])
    row["user_id"] = str(row["user_id"])
    if row.get("scan_id") is not None:
        row["scan_id"] = str(row["scan_id"])
    for key in ("observed_at", "created_at"):
        if row.get(key) is not None:
            row[key] = row[key].isoformat() if hasattr(row[key], "isoformat") else str(row[key])
    return row


# ---------- Endpoints ----------

@router.post("/observations", status_code=201)
def save_observation(payload: CreateObservationRequest, principal: dict = Depends(current_principal)):
    """Luu 1 nhat ky quan sat (tu man SaveObservation cua App)."""
    principal_id = uuid.UUID(principal['id'])
    if payload.user_id is not None and payload.user_id != principal_id:
        raise HTTPException(status_code=403, detail='Cannot create an observation for another user')
    payload.user_id = principal_id
    if not (-90 <= payload.latitude <= 90 and -180 <= payload.longitude <= 180):
        raise HTTPException(status_code=400, detail="TOA_DO_SAI")
    if payload.visibility not in ("public", "private", "followers"):
        raise HTTPException(status_code=400, detail="VISIBILITY_SAI")
    if not species_exists(payload.species_key):
        raise HTTPException(status_code=404, detail="LOAI_KHONG_TON_TAI")

    try:
        row = create_observation(payload.model_dump())
    except psycopg.Error as exc:
        raise _db_error(exc) from exc
    return _serialize(row)


@router.get("/observations/mine")
def my_observations(
    user_id: uuid.UUID | None = Query(default=None),
    principal: dict = Depends(current_principal),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    """Lich su nhat ky cua user (moi nhat len truoc)."""
    principal_id = uuid.UUID(principal['id'])
    if user_id is not None and user_id != principal_id:
        raise HTTPException(status_code=403, detail='Cannot read another user observations')
    user_id = principal_id
    try:
        items = fetch_user_observations(user_id, limit, offset)
    except psycopg.Error as exc:
        raise _db_error(exc) from exc
    return {"items": [_serialize(i) for i in items], "count": len(items)}
