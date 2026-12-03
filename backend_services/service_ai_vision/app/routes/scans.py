# Microservice Module: scans.py
# API lich su quet (GET /scans) — doc ai_vision.scans, phuc vu man ScanHistory cua App.

# Nạp thành phần cần dùng: uuid.
import uuid
# Nạp thành phần cần dùng: Any.
from typing import Any

# Nạp thành phần cần dùng: psycopg.
import psycopg
# Nạp thành phần cần dùng: APIRouter, Depends, HTTPException.
from fastapi import APIRouter, Depends, HTTPException, Query
# Nạp thành phần cần dùng: Response.
from fastapi.responses import Response
# Nạp thành phần cần dùng: current_principal.
from app.core.authentication import current_principal
# Nạp thành phần cần dùng: BaseModel.
from pydantic import BaseModel

# Nạp thành phần cần dùng: get_dsn.
from app.core.config import get_dsn

# Gán giá trị cho router.
router = APIRouter()


# ---------- Data access (de test mock duoc) ----------

# Định nghĩa hàm fetch_scans và các bước xử lý của hàm.
def fetch_scans(user_id: uuid.UUID | None, limit: int, offset: int) -> list[dict[str, Any]]:
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with conn.cursor() as cur:
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if user_id is not None:
                # Gọi cur.execute để thực hiện bước xử lý.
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
                # Gọi cur.execute để thực hiện bước xử lý.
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
            # Gán giá trị cho cols.
            cols = [d[0] for d in cur.description]
            # Trả kết quả cho nơi gọi hàm.
            return [dict(zip(cols, r)) for r in cur.fetchall()]


# Định nghĩa hàm fetch_scan_count và các bước xử lý của hàm.
def fetch_scan_count(user_id: uuid.UUID | None) -> int:
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with conn.cursor() as cur:
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if user_id is not None:
                # Gọi cur.execute để thực hiện bước xử lý.
                cur.execute(
                    "SELECT count(*) FROM ai_vision.scans WHERE user_id = %s",
                    (user_id,),
                )
            else:
                # Gọi cur.execute để thực hiện bước xử lý.
                cur.execute("SELECT count(*) FROM ai_vision.scans")
            # Trả kết quả cho nơi gọi hàm.
            return cur.fetchone()[0]


# ---------- Endpoint ----------

# Định nghĩa lớp ConfirmScanRequest để nhóm dữ liệu và hành vi liên quan.
class ConfirmScanRequest(BaseModel):
    # Gán giá trị cho user_id.
    user_id: uuid.UUID | None = None
    # Gán giá trị cho species_key.
    species_key: str


# Định nghĩa hàm confirm_scan và các bước xử lý của hàm.
def confirm_scan(
    scan_id: uuid.UUID, user_id: uuid.UUID, species_key: str
) -> dict[str, Any] | None:
    """Cap nhat loai da confirm + dong scan. Tra ve None neu scan khong thuoc user."""
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with conn.cursor() as cur:
            # Gọi cur.execute để thực hiện bước xử lý.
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
            # Gán giá trị cho row.
            row = cur.fetchone()
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if row is None:
                # Trả kết quả cho nơi gọi hàm.
                return None
            # Gán giá trị cho cols.
            cols = [d[0] for d in cur.description]
            # Trả kết quả cho nơi gọi hàm.
            return dict(zip(cols, row))


# Định nghĩa hàm species_exists và các bước xử lý của hàm.
def species_exists(species_key: str) -> bool:
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with conn.cursor() as cur:
            # Gọi cur.execute để thực hiện bước xử lý.
            cur.execute(
                "SELECT 1 FROM biodiversity.species WHERE species_key = %s",
                (species_key,),
            )
            # Trả kết quả cho nơi gọi hàm.
            return cur.fetchone() is not None


@router.post("/scans/{scan_id}/confirm")
def scan_confirm(scan_id: uuid.UUID, payload: ConfirmScanRequest, principal: dict[str, Any] = Depends(current_principal)):
    """User xac nhan loai ket qua scan (tu man IdentificationResult).

    Sau do App goi POST /xp/award (reason='scan_confirm', source_id=scan_id)
    de nhan +50 XP.
    """
    # Gán giá trị cho principal_id.
    principal_id = uuid.UUID(principal['id'])
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if payload.user_id is not None and payload.user_id != principal_id:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=403, detail='Cannot confirm another user scan')
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not species_exists(payload.species_key):
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=404, detail="LOAI_KHONG_TON_TAI")
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho row.
        row = confirm_scan(scan_id, principal_id, payload.species_key)
    except psycopg.Error as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(
            status_code=500, detail=f"DB_LOI: khong confirm duoc scan ({exc})"
        ) from exc
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if row is None:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=404, detail="SCAN_KHONG_TON_TAI_HOAC_KHONG_PHAI_CUA_BAN")

    # Gán giá trị cho row['id'].
    row["id"] = str(row["id"])
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if row.get("user_id") is not None:
        # Gán giá trị cho row['user_id'].
        row["user_id"] = str(row["user_id"])
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if row.get("completed_at") is not None:
        # Gán giá trị cho row['completed_at'].
        row["completed_at"] = row["completed_at"].isoformat()
    # Trả kết quả cho nơi gọi hàm.
    return row


@router.get("/scans")
def list_scans(
    user_id: uuid.UUID | None = Query(default=None),
    principal: dict[str, Any] = Depends(current_principal),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    """Lich su quet — loc theo user_id (neu truyen), phan trang don gian."""
    # Gán giá trị cho principal_id.
    principal_id = uuid.UUID(principal['id'])
    # Gán giá trị cho admin_roles.
    admin_roles = {'super_admin', 'science_moderator'}
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if user_id is not None and user_id != principal_id and not admin_roles.intersection(principal['roles']):
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=403, detail='Cannot read another user scans')
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if user_id is None and not admin_roles.intersection(principal['roles']):
        # Gán giá trị cho user_id.
        user_id = principal_id
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho items.
        items = fetch_scans(user_id, limit, offset)
        # Gán giá trị cho total.
        total = fetch_scan_count(user_id)
    except psycopg.Error as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(
            status_code=500, detail=f"DB_LOI: khong doc duoc lich su quet ({exc})"
        ) from exc

    # UUID/ datetime khong phai JSON-native -> convert
    for item in items:
        # Gán giá trị cho item['id'].
        item["id"] = str(item["id"])
        # Gán giá trị cho item['image_url'].
        item["image_url"] = f"/scans/{item['id']}/image"
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if item.get("user_id") is not None:
            # Gán giá trị cho item['user_id'].
            item["user_id"] = str(item["user_id"])
        # Duyệt lần lượt các phần tử qua key.
        for key in ("created_at", "completed_at"):
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if item.get(key) is not None:
                # Gán giá trị cho item[key].
                item[key] = item[key].isoformat()

    # Trả kết quả cho nơi gọi hàm.
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get("/scans/{scan_id}/image")
def get_scan_image(scan_id: uuid.UUID):
    """Phuc vu anh da scan truc tiep tu PostgreSQL."""
    try:
        with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT image_data, image_mime_type FROM ai_vision.scans WHERE id = %s AND image_data IS NOT NULL",
                (scan_id,),
            )
            row = cur.fetchone()
    except psycopg.Error as exc:
        raise HTTPException(status_code=500, detail=f"DB_LOI: khong doc duoc anh scan ({exc})") from exc

    if row is None or row[0] is None:
        raise HTTPException(status_code=404, detail="Scan image not found")

    return Response(
        content=bytes(row[0]),
        media_type=row[1] or "image/jpeg",
        headers={"Cache-Control": "public, max-age=86400"},
    )
