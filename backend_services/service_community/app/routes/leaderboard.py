# Microservice Module: leaderboard.py
# API bang xep hang (GET /leaderboard) — doc view community.v_leaderboard_top
# (view nay duoc tao boi infrastructure/postgres/sql/02_postgis_patch.sql).

# Nạp thành phần cần dùng: Any.
from typing import Any

# Nạp thành phần cần dùng: psycopg.
import psycopg
# Nạp thành phần cần dùng: APIRouter, HTTPException, Query.
from fastapi import APIRouter, HTTPException, Query

# Nạp thành phần cần dùng: get_dsn.
from app.core.config import get_dsn

# Gán giá trị cho router.
router = APIRouter()

# Gán giá trị cho _PATCH_HINT.
_PATCH_HINT = "infrastructure/postgres/sql/02_postgis_patch.sql"


# Định nghĩa hàm fetch_leaderboard và các bước xử lý của hàm.
def fetch_leaderboard(limit: int) -> list[dict[str, Any]]:
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with conn.cursor() as cur:
            # Gọi cur.execute để thực hiện bước xử lý.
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
            # Gán giá trị cho cols.
            cols = [d[0] for d in cur.description]
            # Gán giá trị cho rows.
            rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    # Duyệt lần lượt các phần tử qua row.
    for row in rows:
        # Gán giá trị cho row['user_id'].
        row["user_id"] = str(row["user_id"])
    # Trả kết quả cho nơi gọi hàm.
    return rows


@router.get("/leaderboard")
def leaderboard(limit: int = Query(default=10, ge=1, le=100)):
    """Top diem XP — doc view da duoc tao boi patch PostGIS."""
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho items.
        items = fetch_leaderboard(limit)
    except psycopg.Error as exc:
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if "does not exist" in str(exc) or "v_leaderboard_top" in str(exc):
            # Báo lỗi để nơi gọi xử lý.
            raise HTTPException(
                status_code=503,
                detail=f"VIEW_CHUA_TAO: {exc}. Hay chay {_PATCH_HINT} truoc.",
            ) from exc
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=500, detail=f"DB_LOI: {exc}") from exc
    # Trả kết quả cho nơi gọi hàm.
    return {"items": items, "count": len(items)}
