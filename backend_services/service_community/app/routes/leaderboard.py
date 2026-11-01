# Microservice Module: leaderboard.py
# API bang xep hang (GET /leaderboard) — doc view community.v_leaderboard_top
# (view nay duoc tao boi infrastructure/postgres/sql/02_postgis_patch.sql).

from typing import Any

import psycopg
from fastapi import APIRouter, HTTPException, Query

from app.core.config import get_dsn

router = APIRouter()

_PATCH_HINT = "infrastructure/postgres/sql/02_postgis_patch.sql"


def fetch_leaderboard(limit: int) -> list[dict[str, Any]]:
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    t.user_id,
                    COALESCE(u.display_name, 'Citizen') AS display_name,
                    COALESCE(SUM(t.points), 0)::INTEGER AS total_xp,
                    DENSE_RANK() OVER (ORDER BY COALESCE(SUM(t.points), 0) DESC, t.user_id ASC) AS rank
                FROM community.xp_transactions t
                LEFT JOIN auth.users u ON u.id::text = t.user_id::text
                GROUP BY t.user_id, u.display_name
                ORDER BY rank
                LIMIT %s
                """,
                (limit,),
            )
            cols = [d[0] for d in cur.description]
            rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    for row in rows:
        row["user_id"] = str(row["user_id"])
    return rows


@router.get("/leaderboard")
def leaderboard(limit: int = Query(default=10, ge=1, le=100)):
    """Top diem XP — doc view da duoc tao boi patch PostGIS."""
    try:
        items = fetch_leaderboard(limit)
    except psycopg.Error as exc:
        if "does not exist" in str(exc) or "v_leaderboard_top" in str(exc):
            raise HTTPException(
                status_code=503,
                detail=f"VIEW_CHUA_TAO: {exc}. Hay chay {_PATCH_HINT} truoc.",
            ) from exc
        raise HTTPException(status_code=500, detail=f"DB_LOI: {exc}") from exc
    return {"items": items, "count": len(items)}
