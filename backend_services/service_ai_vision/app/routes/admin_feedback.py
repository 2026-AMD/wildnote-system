"""Read-only administrative view of persisted scan feedback."""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: Any.
from typing import Any

# Nạp thành phần cần dùng: psycopg.
import psycopg
# Nạp thành phần cần dùng: APIRouter, Depends, Query.
from fastapi import APIRouter, Depends, Query

# Nạp thành phần cần dùng: require_permissions.
from app.core.authentication import require_permissions
# Nạp thành phần cần dùng: get_dsn.
from app.core.config import get_dsn

# Gán giá trị cho router.
router = APIRouter(prefix="/admin/ai-feedback", tags=["Admin - AI feedback"])


@router.get("")
def list_scan_feedback(
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: dict[str, Any] = Depends(require_permissions("ai.feedback.review")),
):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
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
        # Gán giá trị cho columns.
        columns = [column.name for column in cur.description]
        # Gán giá trị cho items.
        items = [dict(zip(columns, row)) for row in cur.fetchall()]
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("SELECT count(*) FROM ai_vision.scan_feedback")
        # Gán giá trị cho total.
        total = cur.fetchone()[0]

    # Duyệt lần lượt các phần tử qua item.
    for item in items:
        # Duyệt lần lượt các phần tử qua key.
        for key in ("id", "scan_id"):
            # Gán giá trị cho item[key].
            item[key] = str(item[key])
        # Gán giá trị cho item['reporter_ref'].
        item["reporter_ref"] = str(item.pop("user_id") or "anonymous")[:8]
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if item.get("created_at") is not None:
            # Gán giá trị cho item['created_at'].
            item["created_at"] = item["created_at"].isoformat()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if item.get("match_score") is not None:
            # Gán giá trị cho item['match_score'].
            item["match_score"] = round(float(item["match_score"]) * 100)

    # Trả kết quả cho nơi gọi hàm.
    return {"items": items, "total": total, "limit": limit, "offset": offset}
