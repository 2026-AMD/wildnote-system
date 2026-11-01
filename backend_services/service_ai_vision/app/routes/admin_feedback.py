"""Read-only administrative view of persisted scan feedback."""
from __future__ import annotations

from typing import Any

import psycopg
from fastapi import APIRouter, Depends, Query

from app.core.authentication import require_permissions
from app.core.config import get_dsn

router = APIRouter(prefix="/admin/ai-feedback", tags=["Admin - AI feedback"])


@router.get("")
def list_scan_feedback(
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: dict[str, Any] = Depends(require_permissions("ai.feedback.review")),
):
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT f.id, f.feedback_type, f.correct_species_key, f.comment, f.created_at,
                      s.id AS scan_id, s.selected_species_key, s.match_score, s.model_version,
                      u.id AS user_id,
                      COALESCE(correct.common_name, f.correct_species_key) AS suggested_species,
                      COALESCE(predicted.common_name, s.selected_species_key) AS predicted_species
               FROM ai_vision.scan_feedback f
               JOIN ai_vision.scans s ON s.id = f.scan_id
               LEFT JOIN auth.users u ON u.id::text = f.user_id::text
               LEFT JOIN biodiversity.species correct
                      ON correct.species_key = f.correct_species_key
               LEFT JOIN biodiversity.species predicted
                      ON predicted.species_key = s.selected_species_key
               ORDER BY f.created_at DESC
               LIMIT %s OFFSET %s""",
            (limit, offset),
        )
        columns = [column.name for column in cur.description]
        items = [dict(zip(columns, row)) for row in cur.fetchall()]
        cur.execute("SELECT count(*) FROM ai_vision.scan_feedback")
        total = cur.fetchone()[0]

    for item in items:
        for key in ("id", "scan_id"):
            item[key] = str(item[key])
        item["reporter_ref"] = str(item.pop("user_id") or "anonymous")[:8]
        if item.get("created_at") is not None:
            item["created_at"] = item["created_at"].isoformat()
        if item.get("match_score") is not None:
            item["match_score"] = round(float(item["match_score"]) * 100)

    return {"items": items, "total": total, "limit": limit, "offset": offset}
