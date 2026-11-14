# Microservice Module: feed_events.py
# Cac API endpoint phuc vu tinh nang mang xa hoi cua cong dong: lay su kien,
# thu thach bao ton hoac bang xep hang nguoi dung (Events / Challenges / Badges).
# (File stub goc chi co comment; da trien khai 3 endpoint GET doc tu community.*)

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


# ---------- Data access (de test mock duoc) ----------

# Định nghĩa hàm fetch_events và các bước xử lý của hàm.
def fetch_events(status: str | None, limit: int, offset: int) -> list[dict[str, Any]]:
    # NOTE: khong dung "%s IS NULL OR ..." — psycopg3 khong suy duoc kieu tham so
    # (loi "could not determine data type of parameter") -> tach 2 nhánh query.
    base_select = """
                SELECT e.id, e.title, e.description, e.starts_at, e.ends_at,
                       e.location_label, e.status,
                       (SELECT count(*) FROM community.event_participants ep
                        WHERE ep.event_id = e.id) AS participant_count
                FROM community.events e
    """
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with conn.cursor() as cur:
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if status is None:
                # Gọi cur.execute để thực hiện bước xử lý.
                cur.execute(
                    base_select
                    + " ORDER BY e.starts_at ASC LIMIT %s OFFSET %s",
                    (limit, offset),
                )
            else:
                # Gọi cur.execute để thực hiện bước xử lý.
                cur.execute(
                    base_select
                    + """
                    WHERE e.status = %s
                    ORDER BY e.starts_at ASC LIMIT %s OFFSET %s
                    """,
                    (status, limit, offset),
                )
            # Gán giá trị cho cols.
            cols = [d[0] for d in cur.description]
            # Trả kết quả cho nơi gọi hàm.
            return [dict(zip(cols, r)) for r in cur.fetchall()]


# Định nghĩa hàm fetch_challenges và các bước xử lý của hàm.
def fetch_challenges(status: str | None, limit: int, offset: int) -> list[dict[str, Any]]:
    # Gán giá trị cho base_select.
    base_select = """
                SELECT c.id, c.title, c.description, c.starts_at, c.ends_at,
                       c.reward_xp, c.status, c.badge_code,
                       c.badge_code AS target_species_key,
                       (SELECT count(*) FROM community.challenge_participants cp
                        WHERE cp.challenge_id = c.id) AS participant_count
                FROM community.conservation_challenges c
    """
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with conn.cursor() as cur:
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if status is None:
                # Gọi cur.execute để thực hiện bước xử lý.
                cur.execute(
                    base_select
                    + " ORDER BY c.starts_at DESC LIMIT %s OFFSET %s",
                    (limit, offset),
                )
            else:
                # Gọi cur.execute để thực hiện bước xử lý.
                cur.execute(
                    base_select
                    + """
                    WHERE c.status = %s
                    ORDER BY c.starts_at DESC LIMIT %s OFFSET %s
                    """,
                    (status, limit, offset),
                )
            # Gán giá trị cho cols.
            cols = [d[0] for d in cur.description]
            # Trả kết quả cho nơi gọi hàm.
            return [dict(zip(cols, r)) for r in cur.fetchall()]


# Định nghĩa hàm fetch_badges và các bước xử lý của hàm.
def fetch_badges(limit: int) -> list[dict[str, Any]]:
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with conn.cursor() as cur:
            # Gọi cur.execute để thực hiện bước xử lý.
            cur.execute(
                """
                SELECT code, name, description, icon_object_key
                FROM community.badges
                ORDER BY name
                LIMIT %s
                """,
                (limit,),
            )
            # Gán giá trị cho cols.
            cols = [d[0] for d in cur.description]
            # Trả kết quả cho nơi gọi hàm.
            return [dict(zip(cols, r)) for r in cur.fetchall()]


# Định nghĩa hàm _db_error và các bước xử lý của hàm.
def _db_error(exc: Exception) -> HTTPException:
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if "does not exist" in str(exc):
        # Trả kết quả cho nơi gọi hàm.
        return HTTPException(
            status_code=503,
            detail=(
                f"DB_CHUA_DU: {exc}. "
                "Kiem tra da chay infrastructure/postgres/sql/01_create_schema_v1_2.sql chua."
            ),
        )
    # Trả kết quả cho nơi gọi hàm.
    return HTTPException(status_code=500, detail=f"DB_LOI: {exc}")


# Định nghĩa hàm _iso và các bước xử lý của hàm.
def _iso(rows: list[dict[str, Any]], keys: tuple[str, ...]) -> None:
    # Duyệt lần lượt các phần tử qua row.
    for row in rows:
        # Gán giá trị cho row['id'].
        row["id"] = str(row["id"])
        # Duyệt lần lượt các phần tử qua key.
        for key in keys:
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if row.get(key) is not None:
                # Gán giá trị cho row[key].
                row[key] = row[key].isoformat()


# ---------- Endpoints ----------

@router.get("/events")
def list_events(
    status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    """Danh sach su kien (mac dinh: tat ca, sap xep theo thoi diem bat dau)."""
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho items.
        items = fetch_events(status, limit, offset)
    except Exception as exc:  # noqa: BLE001
        # Báo lỗi để nơi gọi xử lý.
        raise _db_error(exc) from exc
    # Gọi _iso để thực hiện bước xử lý.
    _iso(items, ("starts_at", "ends_at"))
    # Trả kết quả cho nơi gọi hàm.
    return {"items": items, "count": len(items)}


@router.get("/challenges")
def list_challenges(
    status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    """Danh sach thu thach bao ton (co reward_xp + so nguoi tham gia)."""
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho items.
        items = fetch_challenges(status, limit, offset)
    except Exception as exc:  # noqa: BLE001
        # Báo lỗi để nơi gọi xử lý.
        raise _db_error(exc) from exc
    # Gọi _iso để thực hiện bước xử lý.
    _iso(items, ("starts_at", "ends_at"))
    # Trả kết quả cho nơi gọi hàm.
    return {"items": items, "count": len(items)}


@router.get("/badges")
def list_badges(limit: int = Query(default=100, ge=1, le=300)):
    """Danh sach huy hieu."""
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho items.
        items = fetch_badges(limit)
    except Exception as exc:  # noqa: BLE001
        # Báo lỗi để nơi gọi xử lý.
        raise _db_error(exc) from exc
    # Trả kết quả cho nơi gọi hàm.
    return {"items": items, "count": len(items)}
