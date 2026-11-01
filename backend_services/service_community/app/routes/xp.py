# Microservice Module: xp.py
# API XP/Level (Luat XP da chot nhom 22/10):
#   - POST /xp/award             : +50 XP khi scan confirm hoac save journal (idempotent)
#   - POST /challenges/{id}/complete : award reward_xp (+ badge neu challenge co badge_code)
#   - GET  /xp/{user_id}         : tien do XP/level hien tai
#   - GET  /levels               : bang nguong XP cac level
# Can chay infrastructure/postgres/sql/03_xp_levels.sql truoc (user_xp + level_thresholds).
# NOTE: chua xac thuc JWT (buoc 4) — user_id gui tu client, se doi thanh token.

import uuid
from typing import Any, Literal

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query
from app.core.authentication import current_principal
from pydantic import BaseModel

from app.core.config import get_dsn

router = APIRouter()

# ----- Luat XP (chinh sua o day neu nhom doi chinh sach) -----
XP_SCAN_CONFIRM = 50   # moi scan confirm species 1 lan
XP_JOURNAL_SAVE = 50   # moi observation save vao journal 1 lan
REASON_POINTS: dict[str, int] = {
    "scan_confirm": XP_SCAN_CONFIRM,
    "journal_save": XP_JOURNAL_SAVE,
}

_PATCH_HINT = "infrastructure/postgres/sql/03_xp_levels.sql"


# ---------- Models ----------

class AwardRequest(BaseModel):
    user_id: uuid.UUID
    reason: Literal["scan_confirm", "journal_save"]
    source_id: uuid.UUID  # scan id hoac observation id


class CompleteChallengeRequest(BaseModel):
    user_id: uuid.UUID


# ---------- Helpers: validate nguon XP (doc schema khac, cung DB) ----------

def validate_scan_confirm(user_id: uuid.UUID, scan_id: uuid.UUID) -> None:
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT user_id, selected_species_key FROM ai_vision.scans WHERE id = %s",
                (scan_id,),
            )
            row = cur.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="SCAN_KHONG_TON_TAI")
    owner, species_key = row
    if owner is not None and owner != user_id:
        raise HTTPException(status_code=403, detail="SCAN_KHONG_PHAI_CUA_BAN")
    if species_key is None:
        raise HTTPException(status_code=409, detail="CHUA_XAC_NHAN_LOAI")


def validate_journal_source(user_id: uuid.UUID, observation_id: uuid.UUID) -> None:
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT user_id FROM biodiversity.observations WHERE id = %s",
                (observation_id,),
            )
            row = cur.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="OBSERVATION_KHONG_TON_TAI")
    if row[0] != user_id:
        raise HTTPException(status_code=400, detail="OBSERVATION_KHONG_PHAI_CUA_BAN")


# ---------- Engine XP (cursor-level de dung lai trong 1 transaction) ----------

def _grant_badge(cur, user_id: uuid.UUID, badge_code: str) -> bool:
    """Trao badge (idempotent). Tra ve True neu thuc su trao moi."""
    cur.execute("SELECT id FROM community.badges WHERE code = %s", (badge_code,))
    row = cur.fetchone()
    if row is None:
        return False
    cur.execute(
        """
        INSERT INTO community.user_badges (badge_id, user_id)
        VALUES (%s, %s)
        ON CONFLICT (user_id, badge_id) DO NOTHING
        """,
        (row[0], user_id),
    )
    return cur.rowcount > 0


def _read_summary(cur, user_id: uuid.UUID) -> tuple[int, int]:
    cur.execute(
        "SELECT total_xp, level FROM community.user_xp WHERE user_id = %s",
        (user_id,),
    )
    row = cur.fetchone()
    return (row[0], row[1]) if row else (0, 1)


def _apply_award(
    cur,
    user_id: uuid.UUID,
    reason_code: str,
    source_type: str,
    source_id: uuid.UUID | None,
    points: int,
) -> dict[str, Any]:
    """Ghi ledger XP + cap nhat summary + len level + trao badge (con trong 1 giao dich)."""
    result: dict[str, Any] = {
        "awarded_xp": 0,
        "already_awarded": False,
        "total_xp": 0,
        "level": 1,
        "leveled_up": False,
        "badges_awarded": [],
    }

    if points != 0:
        cur.execute(
            """
            INSERT INTO community.xp_transactions
                (user_id, points, reason_code, source_type, source_id)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (user_id, source_type, source_id) WHERE source_id IS NOT NULL
            DO NOTHING
            RETURNING id
            """,
            (user_id, points, reason_code, source_type, source_id),
        )
        if cur.fetchone() is None:
            result["already_awarded"] = True

    if result["already_awarded"]:
        result["total_xp"], result["level"] = _read_summary(cur, user_id)
        return result

    delta = points
    cur.execute(
        """
        INSERT INTO community.user_xp (user_id, total_xp, level)
        VALUES (%s, %s, 1)
        ON CONFLICT (user_id) DO UPDATE
            SET total_xp = community.user_xp.total_xp + EXCLUDED.total_xp,
                updated_at = now()
        RETURNING total_xp, level
        """,
        (user_id, delta),
    )
    total_xp, old_level = cur.fetchone()

    # Tinh lai level theo nguong tich luy
    cur.execute(
        "SELECT max(level) FROM community.level_thresholds WHERE xp_required <= %s",
        (total_xp,),
    )
    new_level = cur.fetchone()[0] or old_level

    if new_level > old_level:
        cur.execute(
            "UPDATE community.user_xp SET level = %s WHERE user_id = %s",
            (new_level, user_id),
        )
        result["leveled_up"] = True
        cur.execute(
            """
            SELECT badge_code FROM community.level_thresholds
            WHERE level > %s AND level <= %s AND badge_code IS NOT NULL
            ORDER BY level
            """,
            (old_level, new_level),
        )
        for (code,) in cur.fetchall():
            if _grant_badge(cur, user_id, code):
                result["badges_awarded"].append(code)

    result["awarded_xp"] = points
    result["total_xp"] = total_xp
    result["level"] = new_level
    return result


# ---------- Data access (de test mock duoc) ----------

def record_award(
    user_id: uuid.UUID,
    reason_code: str,
    source_type: str,
    source_id: uuid.UUID,
    points: int,
) -> dict[str, Any]:
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            result = _apply_award(
                cur, user_id, reason_code, source_type, source_id, points
            )
    return result


def complete_challenge_tx(
    challenge_id: uuid.UUID, user_id: uuid.UUID
) -> dict[str, Any]:
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT status, reward_xp, badge_code
                FROM community.conservation_challenges WHERE id = %s
                """,
                (challenge_id,),
            )
            ch = cur.fetchone()
            if ch is None:
                raise HTTPException(status_code=404, detail="THU_THACH_KHONG_TON_TAI")
            status, reward_xp, badge_code = ch
            if status != "active":
                raise HTTPException(status_code=409, detail="THU_THACH_KHONG_HOAT_DONG")

            cur.execute(
                """
                SELECT id, completed_at
                FROM community.challenge_participants
                WHERE challenge_id = %s AND user_id = %s
                """,
                (challenge_id, user_id),
            )
            part = cur.fetchone()
            if part is None:
                part_id = uuid.uuid4()
                cur.execute(
                    """
                    INSERT INTO community.challenge_participants (id, challenge_id, user_id, status, joined_at)
                    VALUES (%s, %s, %s, 'in_progress', now())
                    RETURNING id
                    """,
                    (part_id, challenge_id, user_id),
                )
                part = (part_id, None)
            if part[1] is not None:
                raise HTTPException(status_code=409, detail="DA_HOAN_THANH_THU_THACH")

            cur.execute(
                """
                UPDATE community.challenge_participants
                SET status = 'completed', completed_at = now()
                WHERE id = %s
                """,
                (part[0],),
            )

            result = _apply_award(
                cur, user_id, "challenge_complete", "challenge", challenge_id, reward_xp
            )
            if badge_code and _grant_badge(cur, user_id, badge_code):
                result["badges_awarded"].append(badge_code)
            return result


def fetch_user_xp(user_id: uuid.UUID) -> dict[str, Any]:
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT total_xp, level FROM community.user_xp WHERE user_id = %s",
                (user_id,),
            )
            row = cur.fetchone()
    if row is None:
        return {"user_id": str(user_id), "total_xp": 0, "level": 1}
    return {"user_id": str(user_id), "total_xp": row[0], "level": row[1]}


def fetch_levels() -> list[dict[str, Any]]:
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT level, xp_required, badge_code
                FROM community.level_thresholds
                ORDER BY level
                """
            )
            return [
                {"level": r[0], "xp_required": r[1], "badge_code": r[2]}
                for r in cur.fetchall()
            ]


def _db_error(exc: Exception) -> HTTPException:
    msg = str(exc)
    if "does not exist" in msg or "ON CONFLICT" in msg:
        return HTTPException(
            status_code=503,
            detail=f"DB_CHUA_DU: {msg}. Hay chay {_PATCH_HINT} truoc.",
        )
    return HTTPException(status_code=500, detail=f"DB_LOI: {msg}")


# ---------- Endpoints ----------

@router.post("/xp/award")
def xp_award(payload: AwardRequest, principal: dict = Depends(current_principal)):
    """Award XP cho 1 hanh dong da xay ra (idempotent — goi lai khong trung diem).

    reason='scan_confirm' -> source_id = scan id (phai da confirm species)
    reason='journal_save' -> source_id = observation id
    """
    if uuid.UUID(principal['id']) != payload.user_id:
        raise HTTPException(status_code=403, detail='Cannot award XP to another user')
    if payload.reason == "scan_confirm":
        validate_scan_confirm(payload.user_id, payload.source_id)
        source_type = "scan"
    else:
        validate_journal_source(payload.user_id, payload.source_id)
        source_type = "observation"

    try:
        result = record_award(
            payload.user_id,
            payload.reason,
            source_type,
            payload.source_id,
            REASON_POINTS[payload.reason],
        )
    except psycopg.Error as exc:
        raise _db_error(exc) from exc
    return result


@router.post("/challenges/{challenge_id}/join")
def challenge_join(challenge_id: uuid.UUID, principal: dict = Depends(current_principal)):
    """Tham gia mot thu thach bao ton."""
    user_id = uuid.UUID(principal['id'])
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT status, reward_xp, badge_code FROM community.conservation_challenges WHERE id = %s",
                (challenge_id,),
            )
            ch = cur.fetchone()
            if ch is None:
                raise HTTPException(status_code=404, detail="THU_THACH_KHONG_TON_TAI")
            if ch[0] != "active":
                raise HTTPException(status_code=409, detail="THU_THACH_KHONG_HOAT_DONG")

            cur.execute(
                "SELECT id, status FROM community.challenge_participants WHERE challenge_id = %s AND user_id = %s",
                (challenge_id, user_id),
            )
            part = cur.fetchone()
            if part is None:
                part_id = uuid.uuid4()
                cur.execute(
                    """
                    INSERT INTO community.challenge_participants (id, challenge_id, user_id, status, joined_at)
                    VALUES (%s, %s, %s, 'in_progress', now())
                    RETURNING id
                    """,
                    (part_id, challenge_id, user_id),
                )
                conn.commit()
                return {"status": "joined", "participantId": str(part_id)}
            return {"status": part[1], "participantId": str(part[0])}


@router.post("/challenges/{challenge_id}/complete")
def challenge_complete(challenge_id: uuid.UUID, payload: CompleteChallengeRequest, principal: dict = Depends(current_principal)):
    """Hoan thanh thu thach: award reward_xp + badge (neu co) + danh dau completed_at."""
    if uuid.UUID(principal['id']) != payload.user_id:
        raise HTTPException(status_code=403, detail='Cannot complete a challenge for another user')
    try:
        result = complete_challenge_tx(challenge_id, payload.user_id)
    except HTTPException:
        raise
    except psycopg.Error as exc:
        raise _db_error(exc) from exc
    return result


@router.get("/xp/{user_id}")
def xp_progress(user_id: uuid.UUID, principal: dict = Depends(current_principal)):
    """Tien do XP/level cua 1 user."""
    if uuid.UUID(principal['id']) != user_id and 'super_admin' not in principal['roles']:
        raise HTTPException(status_code=403, detail='Cannot read another user XP')
    try:
        summary = fetch_user_xp(user_id)
        thresholds = fetch_levels()
    except psycopg.Error as exc:
        raise _db_error(exc) from exc

    total = summary["total_xp"]
    level = summary["level"]
    cur_th = next((t for t in thresholds if t["level"] == level), None)
    nxt = next((t for t in thresholds if t["level"] > level), None)

    xp_this_level = total - cur_th["xp_required"] if cur_th else total
    if cur_th and nxt:
        need = nxt["xp_required"] - cur_th["xp_required"]
        xp_to_next = nxt["xp_required"] - total
        percent = round(100 * xp_this_level / need, 1) if need else 100.0
    else:
        xp_to_next = None
        percent = 100.0

    return {
        **summary,
        "xp_this_level": xp_this_level,
        "xp_to_next_level": xp_to_next,
        "next_level": nxt["level"] if nxt else None,
        "percent": percent,
    }


@router.get("/levels")
def list_levels():
    """Bang nguong XP cac level (frontend hien Progress theo day)."""
    try:
        items = fetch_levels()
    except psycopg.Error as exc:
        raise _db_error(exc) from exc
    return {"items": items, "count": len(items)}
