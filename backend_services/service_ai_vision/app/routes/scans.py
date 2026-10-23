# Microservice Module: scans.py
# API lich su quet (GET /scans) — doc ai_vision.scans, phuc vu man ScanHistory cua App.

import uuid
from typing import Any

import psycopg
from fastapi import APIRouter, HTTPException, Query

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

@router.get("/scans")
def list_scans(
    user_id: uuid.UUID | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    """Lich su quet — loc theo user_id (neu truyen), phan trang don gian."""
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
