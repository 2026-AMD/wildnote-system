# Microservice Module: xp.py
# API XP/Level (Luat XP da chot nhom 22/10):
#   - POST /xp/award             : +50 XP khi scan confirm hoac save journal (idempotent)
#   - POST /challenges/{id}/complete : award reward_xp (+ badge neu challenge co badge_code)
#   - GET  /xp/{user_id}         : tien do XP/level hien tai
#   - GET  /levels               : bang nguong XP cac level
# Can chay infrastructure/postgres/sql/03_xp_levels.sql truoc (user_xp + level_thresholds).
# NOTE: chua xac thuc JWT (buoc 4) — user_id gui tu client, se doi thanh token.

# Nạp thành phần cần dùng: uuid.
import uuid
# Nạp thành phần cần dùng: Any, Literal.
from typing import Any, Literal

# Nạp thành phần cần dùng: psycopg.
import psycopg
# Nạp thành phần cần dùng: APIRouter, Depends, HTTPException.
from fastapi import APIRouter, Depends, HTTPException, Query
# Nạp thành phần cần dùng: current_principal.
from app.core.authentication import current_principal
# Nạp thành phần cần dùng: BaseModel.
from pydantic import BaseModel

# Nạp thành phần cần dùng: get_dsn.
from app.core.config import get_dsn

# Gán giá trị cho router.
router = APIRouter()

# ----- Luat XP (chinh sua o day neu nhom doi chinh sach) -----
XP_SCAN_CONFIRM = 50   # moi scan confirm species 1 lan
# Gán giá trị cho XP_JOURNAL_SAVE.
XP_JOURNAL_SAVE = 50   # moi observation save vao journal 1 lan
# Gán giá trị cho REASON_POINTS.
REASON_POINTS: dict[str, int] = {
    "scan_confirm": XP_SCAN_CONFIRM,
    "journal_save": XP_JOURNAL_SAVE,
}

# Gán giá trị cho _PATCH_HINT.
_PATCH_HINT = "infrastructure/postgres/sql/03_xp_levels.sql"


# ---------- Models ----------

# Định nghĩa lớp AwardRequest để nhóm dữ liệu và hành vi liên quan.
class AwardRequest(BaseModel):
    # Gán giá trị cho user_id.
    user_id: uuid.UUID
    # Gán giá trị cho reason.
    reason: Literal["scan_confirm", "journal_save"]
    # Gán giá trị cho source_id.
    source_id: uuid.UUID  # scan id hoac observation id


# Định nghĩa lớp CompleteChallengeRequest để nhóm dữ liệu và hành vi liên quan.
class CompleteChallengeRequest(BaseModel):
    # Gán giá trị cho user_id.
    user_id: uuid.UUID


# ---------- Helpers: validate nguon XP (doc schema khac, cung DB) ----------

# Định nghĩa hàm validate_scan_confirm và các bước xử lý của hàm.
def validate_scan_confirm(user_id: uuid.UUID, scan_id: uuid.UUID) -> None:
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with conn.cursor() as cur:
            # Gọi cur.execute để thực hiện bước xử lý.
            cur.execute(
                "SELECT user_id, selected_species_key FROM ai_vision.scans WHERE id = %s",
                (scan_id,),
            )
            # Gán giá trị cho row.
            row = cur.fetchone()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if row is None:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=404, detail="SCAN_KHONG_TON_TAI")
    # Gán giá trị cho (owner, species_key).
    owner, species_key = row
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if owner is not None and owner != user_id:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=403, detail="SCAN_KHONG_PHAI_CUA_BAN")
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if species_key is None:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=409, detail="CHUA_XAC_NHAN_LOAI")


# Định nghĩa hàm validate_journal_source và các bước xử lý của hàm.
def validate_journal_source(user_id: uuid.UUID, observation_id: uuid.UUID) -> None:
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with conn.cursor() as cur:
            # Gọi cur.execute để thực hiện bước xử lý.
            cur.execute(
                "SELECT user_id FROM biodiversity.observations WHERE id = %s",
                (observation_id,),
            )
            # Gán giá trị cho row.
            row = cur.fetchone()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if row is None:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=404, detail="OBSERVATION_KHONG_TON_TAI")
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if row[0] != user_id:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=400, detail="OBSERVATION_KHONG_PHAI_CUA_BAN")


# ---------- Engine XP (cursor-level de dung lai trong 1 transaction) ----------

# Định nghĩa hàm _grant_badge và các bước xử lý của hàm.
def _grant_badge(cur, user_id: uuid.UUID, badge_code: str) -> bool:
    """Trao badge (idempotent). Tra ve True neu thuc su trao moi."""
    # Gọi cur.execute để thực hiện bước xử lý.
    cur.execute("SELECT id FROM community.badges WHERE code = %s", (badge_code,))
    # Gán giá trị cho row.
    row = cur.fetchone()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if row is None:
        # Trả kết quả cho nơi gọi hàm.
        return False
    # Gọi cur.execute để thực hiện bước xử lý.
    cur.execute(
        """
        INSERT INTO community.user_badges (badge_id, user_id)
        VALUES (%s, %s)
        ON CONFLICT (user_id, badge_id) DO NOTHING
        """,
        (row[0], user_id),
    )
    # Trả kết quả cho nơi gọi hàm.
    return cur.rowcount > 0


# Định nghĩa hàm _read_summary và các bước xử lý của hàm.
def _read_summary(cur, user_id: uuid.UUID) -> tuple[int, int]:
    # Gọi cur.execute để thực hiện bước xử lý.
    cur.execute(
        "SELECT total_xp, level FROM community.user_xp WHERE user_id = %s",
        (user_id,),
    )
    # Gán giá trị cho row.
    row = cur.fetchone()
    # Trả kết quả cho nơi gọi hàm.
    return (row[0], row[1]) if row else (0, 1)


# Định nghĩa hàm _apply_award và các bước xử lý của hàm.
def _apply_award(
    cur,
    user_id: uuid.UUID,
    reason_code: str,
    source_type: str,
    source_id: uuid.UUID | None,
    points: int,
) -> dict[str, Any]:
    """Ghi ledger XP + cap nhat summary + len level + trao badge (con trong 1 giao dich)."""
    # Gán giá trị cho result.
    result: dict[str, Any] = {
        "awarded_xp": 0,
        "already_awarded": False,
        "total_xp": 0,
        "level": 1,
        "leveled_up": False,
        "badges_awarded": [],
    }

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if points != 0:
        # Gọi cur.execute để thực hiện bước xử lý.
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
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if cur.fetchone() is None:
            # Gán giá trị cho result['already_awarded'].
            result["already_awarded"] = True

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if result["already_awarded"]:
        # Gán giá trị cho (result['total_xp'], result['level']).
        result["total_xp"], result["level"] = _read_summary(cur, user_id)
        # Trả kết quả cho nơi gọi hàm.
        return result

    # Gán giá trị cho delta.
    delta = points
    # Gọi cur.execute để thực hiện bước xử lý.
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
    # Gán giá trị cho (total_xp, old_level).
    total_xp, old_level = cur.fetchone()

    # Tinh lai level theo nguong tich luy
    cur.execute(
        "SELECT max(level) FROM community.level_thresholds WHERE xp_required <= %s",
        (total_xp,),
    )
    # Gán giá trị cho new_level.
    new_level = cur.fetchone()[0] or old_level

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if new_level > old_level:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            "UPDATE community.user_xp SET level = %s WHERE user_id = %s",
            (new_level, user_id),
        )
        # Gán giá trị cho result['leveled_up'].
        result["leveled_up"] = True
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            """
            SELECT badge_code FROM community.level_thresholds
            WHERE level > %s AND level <= %s AND badge_code IS NOT NULL
            ORDER BY level
            """,
            (old_level, new_level),
        )
        # Duyệt lần lượt các phần tử qua (code,).
        for (code,) in cur.fetchall():
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if _grant_badge(cur, user_id, code):
                # Gọi result['badges_awarded'].append để thực hiện bước xử lý.
                result["badges_awarded"].append(code)

    # Gán giá trị cho result['awarded_xp'].
    result["awarded_xp"] = points
    # Gán giá trị cho result['total_xp'].
    result["total_xp"] = total_xp
    # Gán giá trị cho result['level'].
    result["level"] = new_level
    # Trả kết quả cho nơi gọi hàm.
    return result


# ---------- Data access (de test mock duoc) ----------

# Định nghĩa hàm record_award và các bước xử lý của hàm.
def record_award(
    user_id: uuid.UUID,
    reason_code: str,
    source_type: str,
    source_id: uuid.UUID,
    points: int,
) -> dict[str, Any]:
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with conn.cursor() as cur:
            # Gán giá trị cho result.
            result = _apply_award(
                cur, user_id, reason_code, source_type, source_id, points
            )
    # Trả kết quả cho nơi gọi hàm.
    return result


# Định nghĩa hàm complete_challenge_tx và các bước xử lý của hàm.
def complete_challenge_tx(
    challenge_id: uuid.UUID, user_id: uuid.UUID
) -> dict[str, Any]:
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with conn.cursor() as cur:
            # Gọi cur.execute để thực hiện bước xử lý.
            cur.execute(
                """
                SELECT status, reward_xp, badge_code
                FROM community.conservation_challenges WHERE id = %s
                """,
                (challenge_id,),
            )
            # Gán giá trị cho ch.
            ch = cur.fetchone()
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if ch is None:
                # Báo lỗi để nơi gọi xử lý.
                raise HTTPException(status_code=404, detail="THU_THACH_KHONG_TON_TAI")
            # Gán giá trị cho (status, reward_xp, badge_code).
            status, reward_xp, badge_code = ch
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if status != "active":
                # Báo lỗi để nơi gọi xử lý.
                raise HTTPException(status_code=409, detail="THU_THACH_KHONG_HOAT_DONG")

            # Gọi cur.execute để thực hiện bước xử lý.
            cur.execute(
                """
                SELECT id, completed_at
                FROM community.challenge_participants
                WHERE challenge_id = %s AND user_id = %s
                """,
                (challenge_id, user_id),
            )
            # Gán giá trị cho part.
            part = cur.fetchone()
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if part is None:
                # Gán giá trị cho part_id.
                part_id = uuid.uuid4()
                # Gọi cur.execute để thực hiện bước xử lý.
                cur.execute(
                    """
                    INSERT INTO community.challenge_participants (id, challenge_id, user_id, status, joined_at)
                    VALUES (%s, %s, %s, 'in_progress', now())
                    RETURNING id
                    """,
                    (part_id, challenge_id, user_id),
                )
                # Gán giá trị cho part.
                part = (part_id, None)
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if part[1] is not None:
                # Báo lỗi để nơi gọi xử lý.
                raise HTTPException(status_code=409, detail="DA_HOAN_THANH_THU_THACH")

            # Gọi cur.execute để thực hiện bước xử lý.
            cur.execute(
                """
                UPDATE community.challenge_participants
                SET status = 'completed', completed_at = now()
                WHERE id = %s
                """,
                (part[0],),
            )

            # Gán giá trị cho result.
            result = _apply_award(
                cur, user_id, "challenge_complete", "challenge", challenge_id, reward_xp
            )
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if badge_code and _grant_badge(cur, user_id, badge_code):
                # Gọi result['badges_awarded'].append để thực hiện bước xử lý.
                result["badges_awarded"].append(badge_code)
            # Trả kết quả cho nơi gọi hàm.
            return result


# Định nghĩa hàm fetch_user_xp và các bước xử lý của hàm.
def fetch_user_xp(user_id: uuid.UUID) -> dict[str, Any]:
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with conn.cursor() as cur:
            # Gọi cur.execute để thực hiện bước xử lý.
            cur.execute(
                "SELECT total_xp, level FROM community.user_xp WHERE user_id = %s",
                (user_id,),
            )
            # Gán giá trị cho row.
            row = cur.fetchone()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if row is None:
        # Trả kết quả cho nơi gọi hàm.
        return {"user_id": str(user_id), "total_xp": 0, "level": 1}
    # Trả kết quả cho nơi gọi hàm.
    return {"user_id": str(user_id), "total_xp": row[0], "level": row[1]}


# Định nghĩa hàm fetch_levels và các bước xử lý của hàm.
def fetch_levels() -> list[dict[str, Any]]:
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with conn.cursor() as cur:
            # Gọi cur.execute để thực hiện bước xử lý.
            cur.execute(
                """
                SELECT level, xp_required, badge_code
                FROM community.level_thresholds
                ORDER BY level
                """
            )
            # Trả kết quả cho nơi gọi hàm.
            return [
                {"level": r[0], "xp_required": r[1], "badge_code": r[2]}
                for r in cur.fetchall()
            ]


# Định nghĩa hàm _db_error và các bước xử lý của hàm.
def _db_error(exc: Exception) -> HTTPException:
    # Gán giá trị cho msg.
    msg = str(exc)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if "does not exist" in msg or "ON CONFLICT" in msg:
        # Trả kết quả cho nơi gọi hàm.
        return HTTPException(
            status_code=503,
            detail=f"DB_CHUA_DU: {msg}. Hay chay {_PATCH_HINT} truoc.",
        )
    # Trả kết quả cho nơi gọi hàm.
    return HTTPException(status_code=500, detail=f"DB_LOI: {msg}")


# ---------- Endpoints ----------

@router.post("/xp/award")
def xp_award(payload: AwardRequest, principal: dict = Depends(current_principal)):
    """Award XP cho 1 hanh dong da xay ra (idempotent — goi lai khong trung diem).

    reason='scan_confirm' -> source_id = scan id (phai da confirm species)
    reason='journal_save' -> source_id = observation id
    """
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if uuid.UUID(principal['id']) != payload.user_id:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=403, detail='Cannot award XP to another user')
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if payload.reason == "scan_confirm":
        # Gọi validate_scan_confirm để thực hiện bước xử lý.
        validate_scan_confirm(payload.user_id, payload.source_id)
        # Gán giá trị cho source_type.
        source_type = "scan"
    else:
        # Gọi validate_journal_source để thực hiện bước xử lý.
        validate_journal_source(payload.user_id, payload.source_id)
        # Gán giá trị cho source_type.
        source_type = "observation"

    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho result.
        result = record_award(
            payload.user_id,
            payload.reason,
            source_type,
            payload.source_id,
            REASON_POINTS[payload.reason],
        )
    except psycopg.Error as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise _db_error(exc) from exc
    # Trả kết quả cho nơi gọi hàm.
    return result


@router.post("/challenges/{challenge_id}/join")
def challenge_join(challenge_id: uuid.UUID, principal: dict = Depends(current_principal)):
    """Tham gia mot thu thach bao ton."""
    # Gán giá trị cho user_id.
    user_id = uuid.UUID(principal['id'])
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with conn.cursor() as cur:
            # Gọi cur.execute để thực hiện bước xử lý.
            cur.execute(
                "SELECT status, reward_xp, badge_code FROM community.conservation_challenges WHERE id = %s",
                (challenge_id,),
            )
            # Gán giá trị cho ch.
            ch = cur.fetchone()
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if ch is None:
                # Báo lỗi để nơi gọi xử lý.
                raise HTTPException(status_code=404, detail="THU_THACH_KHONG_TON_TAI")
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if ch[0] != "active":
                # Báo lỗi để nơi gọi xử lý.
                raise HTTPException(status_code=409, detail="THU_THACH_KHONG_HOAT_DONG")

            # Gọi cur.execute để thực hiện bước xử lý.
            cur.execute(
                "SELECT id, status FROM community.challenge_participants WHERE challenge_id = %s AND user_id = %s",
                (challenge_id, user_id),
            )
            # Gán giá trị cho part.
            part = cur.fetchone()
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if part is None:
                # Gán giá trị cho part_id.
                part_id = uuid.uuid4()
                # Gọi cur.execute để thực hiện bước xử lý.
                cur.execute(
                    """
                    INSERT INTO community.challenge_participants (id, challenge_id, user_id, status, joined_at)
                    VALUES (%s, %s, %s, 'in_progress', now())
                    RETURNING id
                    """,
                    (part_id, challenge_id, user_id),
                )
                # Gọi conn.commit để thực hiện bước xử lý.
                conn.commit()
                # Trả kết quả cho nơi gọi hàm.
                return {"status": "joined", "participantId": str(part_id)}
            # Trả kết quả cho nơi gọi hàm.
            return {"status": part[1], "participantId": str(part[0])}


@router.post("/challenges/{challenge_id}/complete")
def challenge_complete(challenge_id: uuid.UUID, payload: CompleteChallengeRequest, principal: dict = Depends(current_principal)):
    """Hoan thanh thu thach: award reward_xp + badge (neu co) + danh dau completed_at."""
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if uuid.UUID(principal['id']) != payload.user_id:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=403, detail='Cannot complete a challenge for another user')
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho result.
        result = complete_challenge_tx(challenge_id, payload.user_id)
    except HTTPException:
        # Báo lỗi để nơi gọi xử lý.
        raise
    except psycopg.Error as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise _db_error(exc) from exc
    # Trả kết quả cho nơi gọi hàm.
    return result


@router.get("/xp/{user_id}")
def xp_progress(user_id: uuid.UUID, principal: dict = Depends(current_principal)):
    """Tien do XP/level cua 1 user."""
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if uuid.UUID(principal['id']) != user_id and 'super_admin' not in principal['roles']:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=403, detail='Cannot read another user XP')
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho summary.
        summary = fetch_user_xp(user_id)
        # Gán giá trị cho thresholds.
        thresholds = fetch_levels()
    except psycopg.Error as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise _db_error(exc) from exc

    # Gán giá trị cho total.
    total = summary["total_xp"]
    # Gán giá trị cho level.
    level = summary["level"]
    # Gán giá trị cho cur_th.
    cur_th = next((t for t in thresholds if t["level"] == level), None)
    # Gán giá trị cho nxt.
    nxt = next((t for t in thresholds if t["level"] > level), None)

    # Gán giá trị cho xp_this_level.
    xp_this_level = total - cur_th["xp_required"] if cur_th else total
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if cur_th and nxt:
        # Gán giá trị cho need.
        need = nxt["xp_required"] - cur_th["xp_required"]
        # Gán giá trị cho xp_to_next.
        xp_to_next = nxt["xp_required"] - total
        # Gán giá trị cho percent.
        percent = round(100 * xp_this_level / need, 1) if need else 100.0
    else:
        # Gán giá trị cho xp_to_next.
        xp_to_next = None
        # Gán giá trị cho percent.
        percent = 100.0

    # Trả kết quả cho nơi gọi hàm.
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
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho items.
        items = fetch_levels()
    except psycopg.Error as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise _db_error(exc) from exc
    # Trả kết quả cho nơi gọi hàm.
    return {"items": items, "count": len(items)}
