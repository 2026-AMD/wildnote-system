# Microservice Module: observations.py
# API ghi nhat ky quan sat (luu vao journal):
#   - POST /observations           : tao 1 observation (luu Species tu App)
#   - GET  /observations/mine      : lich su nhat ky cua 1 user
# Du lieu vao biodiversity.observations; sau khi chay 02_postgis_patch.sql
# thi cot geom se tu dong dien tu latitude/longitude boi trigger.
# NOTE: chua xac thuc JWT (buoc 4) — user_id gui tu client.

# Nạp thành phần cần dùng: uuid.
import uuid
# Nạp thành phần cần dùng: datetime.
from datetime import datetime
# Nạp thành phần cần dùng: Any.
from typing import Any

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


# Định nghĩa lớp CreateObservationRequest để nhóm dữ liệu và hành vi liên quan.
class CreateObservationRequest(BaseModel):
    # Gán giá trị cho user_id.
    user_id: uuid.UUID | None = None
    # Gán giá trị cho species_key.
    species_key: str
    # Gán giá trị cho latitude.
    latitude: float
    # Gán giá trị cho longitude.
    longitude: float
    # Gán giá trị cho observed_at.
    observed_at: datetime | None = None
    # Gán giá trị cho notes.
    notes: str | None = None
    # Gán giá trị cho scan_id.
    scan_id: uuid.UUID | None = None
    # Gán giá trị cho visibility.
    visibility: str = "public"


# ---------- Data access (de test mock duoc) ----------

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


# Định nghĩa hàm create_observation và các bước xử lý của hàm.
def create_observation(payload: dict[str, Any]) -> dict[str, Any]:
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with conn.cursor() as cur:
            # Gọi cur.execute để thực hiện bước xử lý.
            cur.execute(
                """
                INSERT INTO biodiversity.observations
                    (user_id, species_key, scan_id, latitude, longitude,
                     observed_at, notes, visibility)
                VALUES (%s, %s, %s, %s, %s,
                        COALESCE(%s, now()), %s, %s)
                RETURNING id, user_id, species_key, scan_id, latitude, longitude,
                          observed_at, notes, visibility, status, created_at
                """,
                (
                    payload["user_id"],
                    payload["species_key"],
                    payload.get("scan_id"),
                    payload["latitude"],
                    payload["longitude"],
                    payload.get("observed_at"),
                    payload.get("notes"),
                    payload["visibility"],
                ),
            )
            # Gán giá trị cho cols.
            cols = [d[0] for d in cur.description]
            # Trả kết quả cho nơi gọi hàm.
            return dict(zip(cols, cur.fetchone()))


# Định nghĩa hàm fetch_user_observations và các bước xử lý của hàm.
def fetch_user_observations(
    user_id: uuid.UUID, limit: int, offset: int
) -> list[dict[str, Any]]:
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with conn.cursor() as cur:
            # Gọi cur.execute để thực hiện bước xử lý.
            cur.execute(
                """
                SELECT o.id, o.user_id, o.species_key, s.common_name, o.scan_id,
                       o.latitude, o.longitude, o.observed_at, o.notes,
                       o.visibility, o.status, o.created_at
                FROM biodiversity.observations o
                LEFT JOIN biodiversity.species s ON s.species_key = o.species_key
                WHERE o.user_id = %s
                ORDER BY o.created_at DESC
                LIMIT %s OFFSET %s
                """,
                (user_id, limit, offset),
            )
            # Gán giá trị cho cols.
            cols = [d[0] for d in cur.description]
            # Trả kết quả cho nơi gọi hàm.
            return [dict(zip(cols, r)) for r in cur.fetchall()]


# Định nghĩa hàm _db_error và các bước xử lý của hàm.
def _db_error(exc: Exception) -> HTTPException:
    # Gán giá trị cho msg.
    msg = str(exc)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if "does not exist" in msg:
        # Trả kết quả cho nơi gọi hàm.
        return HTTPException(
            status_code=503,
            detail=(
                f"DB_CHUA_DU: {msg}. "
                "Kiem tra da chay infrastructure/postgres/sql/01_create_schema_v1_2.sql chua."
            ),
        )
    # Trả kết quả cho nơi gọi hàm.
    return HTTPException(status_code=500, detail=f"DB_LOI: {msg}")


# Định nghĩa hàm _serialize và các bước xử lý của hàm.
def _serialize(row: dict[str, Any]) -> dict[str, Any]:
    # Gán giá trị cho row['id'].
    row["id"] = str(row["id"])
    # Gán giá trị cho row['user_id'].
    row["user_id"] = str(row["user_id"])
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if row.get("scan_id") is not None:
        # Gán giá trị cho row['scan_id'].
        row["scan_id"] = str(row["scan_id"])
    # Duyệt lần lượt các phần tử qua key.
    for key in ("observed_at", "created_at"):
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if row.get(key) is not None:
            # Gán giá trị cho row[key].
            row[key] = row[key].isoformat() if hasattr(row[key], "isoformat") else str(row[key])
    # Trả kết quả cho nơi gọi hàm.
    return row


# ---------- Endpoints ----------

@router.post("/observations", status_code=201)
def save_observation(payload: CreateObservationRequest, principal: dict = Depends(current_principal)):
    """Luu 1 nhat ky quan sat (tu man SaveObservation cua App)."""
    # Gán giá trị cho principal_id.
    principal_id = uuid.UUID(principal['id'])
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if payload.user_id is not None and payload.user_id != principal_id:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=403, detail='Cannot create an observation for another user')
    # Gán giá trị cho payload.user_id.
    payload.user_id = principal_id
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not (-90 <= payload.latitude <= 90 and -180 <= payload.longitude <= 180):
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=400, detail="TOA_DO_SAI")
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if payload.visibility not in ("public", "private", "followers"):
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=400, detail="VISIBILITY_SAI")
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not species_exists(payload.species_key):
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=404, detail="LOAI_KHONG_TON_TAI")

    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho row.
        row = create_observation(payload.model_dump())
    except psycopg.Error as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise _db_error(exc) from exc
    # Trả kết quả cho nơi gọi hàm.
    return _serialize(row)


@router.get("/observations/mine")
def my_observations(
    user_id: uuid.UUID | None = Query(default=None),
    principal: dict = Depends(current_principal),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    """Lich su nhat ky cua user (moi nhat len truoc)."""
    # Gán giá trị cho principal_id.
    principal_id = uuid.UUID(principal['id'])
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if user_id is not None and user_id != principal_id:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=403, detail='Cannot read another user observations')
    # Gán giá trị cho user_id.
    user_id = principal_id
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho items.
        items = fetch_user_observations(user_id, limit, offset)
    except psycopg.Error as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise _db_error(exc) from exc
    # Trả kết quả cho nơi gọi hàm.
    return {"items": [_serialize(i) for i in items], "count": len(items)}
