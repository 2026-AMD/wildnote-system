# Microservice Module: feed_events.py
# Cac API endpoint phuc vu tinh nang mang xa hoi cua cong dong: lay su kien,
# thu thach bao ton hoac bang xep hang nguoi dung (Events / Challenges / Badges).
# (File stub goc chi co comment; da trien khai 3 endpoint GET doc tu community.*)

from typing import Any

import psycopg
from fastapi import APIRouter, HTTPException, Query

from app.core.config import get_dsn

router = APIRouter()


# ---------- Data access (de test mock duoc) ----------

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
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            if status is None:
                cur.execute(
                    base_select
                    + " ORDER BY e.starts_at ASC LIMIT %s OFFSET %s",
                    (limit, offset),
                )
            else:
                cur.execute(
                    base_select
                    + """
                    WHERE e.status = %s
                    ORDER BY e.starts_at ASC LIMIT %s OFFSET %s
                    """,
                    (status, limit, offset),
                )
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, r)) for r in cur.fetchall()]


def fetch_challenges(status: str | None, limit: int, offset: int) -> list[dict[str, Any]]:
    base_select = """
                SELECT c.id, c.title, c.description, c.starts_at, c.ends_at,
                       c.reward_xp, c.status, c.badge_code,
                       c.badge_code AS target_species_key,
                       (SELECT count(*) FROM community.challenge_participants cp
                        WHERE cp.challenge_id = c.id) AS participant_count
                FROM community.conservation_challenges c
    """
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            if status is None:
                cur.execute(
                    base_select
                    + " ORDER BY c.starts_at DESC LIMIT %s OFFSET %s",
                    (limit, offset),
                )
            else:
                cur.execute(
                    base_select
                    + """
                    WHERE c.status = %s
                    ORDER BY c.starts_at DESC LIMIT %s OFFSET %s
                    """,
                    (status, limit, offset),
                )
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, r)) for r in cur.fetchall()]


def fetch_badges(limit: int) -> list[dict[str, Any]]:
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT code, name, description, icon_object_key
                FROM community.badges
                ORDER BY name
                LIMIT %s
                """,
                (limit,),
            )
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, r)) for r in cur.fetchall()]


def _db_error(exc: Exception) -> HTTPException:
    if "does not exist" in str(exc):
        return HTTPException(
            status_code=503,
            detail=(
                f"DB_CHUA_DU: {exc}. "
                "Kiem tra da chay infrastructure/postgres/sql/01_create_schema_v1_2.sql chua."
            ),
        )
    return HTTPException(status_code=500, detail=f"DB_LOI: {exc}")


def _iso(rows: list[dict[str, Any]], keys: tuple[str, ...]) -> None:
    for row in rows:
        row["id"] = str(row["id"])
        for key in keys:
            if row.get(key) is not None:
                row[key] = row[key].isoformat()


# ---------- Endpoints ----------

@router.get("/events")
def list_events(
    status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    """Danh sach su kien (mac dinh: tat ca, sap xep theo thoi diem bat dau)."""
    try:
        items = fetch_events(status, limit, offset)
    except Exception as exc:  # noqa: BLE001
        raise _db_error(exc) from exc
    _iso(items, ("starts_at", "ends_at"))
    return {"items": items, "count": len(items)}


@router.get("/challenges")
def list_challenges(
    status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    """Danh sach thu thach bao ton (co reward_xp + so nguoi tham gia)."""
    try:
        items = fetch_challenges(status, limit, offset)
    except Exception as exc:  # noqa: BLE001
        raise _db_error(exc) from exc
    _iso(items, ("starts_at", "ends_at"))
    return {"items": items, "count": len(items)}


@router.get("/badges")
def list_badges(limit: int = Query(default=100, ge=1, le=300)):
    """Danh sach huy hieu."""
    try:
        items = fetch_badges(limit)
    except Exception as exc:  # noqa: BLE001
        raise _db_error(exc) from exc
    return {"items": items, "count": len(items)}
