# Microservice Module: scans.py
# API lich su quet (GET /scans) — doc ai_vision.scans, phuc vu man ScanHistory cua App.

import uuid
from typing import Any

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query
from app.core.authentication import current_principal
from pydantic import BaseModel

from app.core.config import get_dsn

router = APIRouter()


# ---------- Data access (de test mock duoc) ----------

def fetch_scans(user_id: uuid.UUID | None, limit: int, offset: int) -> list[dict[str, Any]]:
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            if user_id is not None:
                cur.execute(
                    """
                    SELECT id, user_id, image_object_key, status, model_version,
                           selected_species_key, match_score, created_at, completed_at
                    FROM ai_vision.scans
                    WHERE user_id = %s
                    ORDER BY created_at DESC
                    LIMIT %s OFFSET %s
                    """,
                    (user_id, limit, offset),
                )
            else:
                cur.execute(
                    """
                    SELECT id, user_id, image_object_key, status, model_version,
                           selected_species_key, match_score, created_at, completed_at
                    FROM ai_vision.scans
                    ORDER BY created_at DESC
                    LIMIT %s OFFSET %s
                    """,
                    (limit, offset),
                )
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, r)) for r in cur.fetchall()]


def fetch_scan_count(user_id: uuid.UUID | None) -> int:
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            if user_id is not None:
                cur.execute(
                    "SELECT count(*) FROM ai_vision.scans WHERE user_id = %s",
                    (user_id,),
                )
            else:
                cur.execute("SELECT count(*) FROM ai_vision.scans")
            return cur.fetchone()[0]


# ---------- Endpoint ----------

class ConfirmScanRequest(BaseModel):
    user_id: uuid.UUID | None = None
    species_key: str


def confirm_scan(
    scan_id: uuid.UUID, user_id: uuid.UUID, species_key: str
) -> dict[str, Any] | None:
    """Cap nhat loai da confirm + dong scan. Tra ve None neu scan khong thuoc user."""
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE ai_vision.scans
                SET selected_species_key = %s,
                    status = 'completed',
                    completed_at = now()
                WHERE id = %s AND (user_id = %s OR user_id IS NULL)
                RETURNING id, user_id, selected_species_key, status, completed_at
                """,
                (species_key, scan_id, user_id),
            )
            row = cur.fetchone()
            if row is None:
                return None
            cols = [d[0] for d in cur.description]
            return dict(zip(cols, row))


def species_exists(species_key: str) -> bool:
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM biodiversity.species WHERE species_key = %s",
                (species_key,),
            )
            return cur.fetchone() is not None


@router.post("/scans/{scan_id}/confirm")
def scan_confirm(scan_id: uuid.UUID, payload: ConfirmScanRequest, principal: dict[str, Any] = Depends(current_principal)):
    """User xac nhan loai ket qua scan (tu man IdentificationResult).

    Sau do App goi POST /xp/award (reason='scan_confirm', source_id=scan_id)
    de nhan +50 XP.
    """
    principal_id = uuid.UUID(principal['id'])
    if payload.user_id is not None and payload.user_id != principal_id:
        raise HTTPException(status_code=403, detail='Cannot confirm another user scan')
    if not species_exists(payload.species_key):
        raise HTTPException(status_code=404, detail="LOAI_KHONG_TON_TAI")
    try:
        row = confirm_scan(scan_id, principal_id, payload.species_key)
    except psycopg.Error as exc:
        raise HTTPException(
            status_code=500, detail=f"DB_LOI: khong confirm duoc scan ({exc})"
        ) from exc
    if row is None:
        raise HTTPException(status_code=404, detail="SCAN_KHONG_TON_TAI_HOAC_KHONG_PHAI_CUA_BAN")

    row["id"] = str(row["id"])
    if row.get("user_id") is not None:
        row["user_id"] = str(row["user_id"])
    if row.get("completed_at") is not None:
        row["completed_at"] = row["completed_at"].isoformat()
    return row


@router.get("/scans")
def list_scans(
    user_id: uuid.UUID | None = Query(default=None),
    principal: dict[str, Any] = Depends(current_principal),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    """Lich su quet — loc theo user_id (neu truyen), phan trang don gian."""
    principal_id = uuid.UUID(principal['id'])
    admin_roles = {'super_admin', 'science_moderator'}
    if user_id is not None and user_id != principal_id and not admin_roles.intersection(principal['roles']):
        raise HTTPException(status_code=403, detail='Cannot read another user scans')
    if user_id is None and not admin_roles.intersection(principal['roles']):
        user_id = principal_id
    try:
        items = fetch_scans(user_id, limit, offset)
        total = fetch_scan_count(user_id)
    except psycopg.Error as exc:
        raise HTTPException(
            status_code=500, detail=f"DB_LOI: khong doc duoc lich su quet ({exc})"
        ) from exc

    # UUID/ datetime khong phai JSON-native -> convert
    for item in items:
        item["id"] = str(item["id"])
        if item.get("user_id") is not None:
            item["user_id"] = str(item["user_id"])
        for key in ("created_at", "completed_at"):
            if item.get(key) is not None:
                item[key] = item[key].isoformat()

    return {"items": items, "total": total, "limit": limit, "offset": offset}
