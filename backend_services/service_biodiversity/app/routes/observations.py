# Microservice Module: observations.py
# API ghi nhat ky quan sat (luu vao journal):
#   - POST   /observations              : tao 1 observation (kem anh luu truc tiep trong PostgreSQL)
#   - GET    /observations/mine         : lich su nhat ky cua 1 user
#   - GET    /observations/{id}/image   : tra ve anh cua observation tu PostgreSQL
#   - PATCH  /observations/{id}         : cap nhat ghi chu observation cua user
#   - DELETE /observations/{id}         : xoa observation cua user
# Du lieu vao biodiversity.observations + biodiversity.observation_media.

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
# Nạp thành phần cần dùng: Response.
from fastapi.responses import Response
# Nạp thành phần cần dùng: current_principal.
from app.core.authentication import current_principal
# Nạp thành phần cần dùng: BaseModel.
from pydantic import BaseModel

# Nạp thành phần cần dùng: get_dsn.
from app.core.config import get_dsn
# Nạp thành phần cần dùng: StorageError, build_observation_object_key, decode_base64_image, validate_image_bytes.
from app.core.storage import (
    StorageError,
    build_observation_object_key,
    decode_base64_image,
    validate_image_bytes,
)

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
    # Gán giá trị cho image_base64.
    image_base64: str | None = None


# Định nghĩa lớp UpdateObservationRequest để nhóm dữ liệu và hành vi liên quan.
class UpdateObservationRequest(BaseModel):
    # Gán giá trị cho notes.
    notes: str | None = None


# ---------- Data access (de test mock duoc) ----------

# Định nghĩa hàm _ensure_observation_media_columns và các bước xử lý của hàm.
def _ensure_observation_media_columns(cur) -> None:
    """Dam bao bang biodiversity.observation_media da co cot image_data va mime_type."""
    cur.execute(
        """SELECT count(*) FROM information_schema.columns
           WHERE table_schema='biodiversity'
             AND table_name='observation_media'
             AND column_name IN ('image_data', 'mime_type')"""
    )
    if cur.fetchone()[0] >= 2:
        return
    try:
        cur.execute("SAVEPOINT sp_obs_media_cols")
        cur.execute(
            """ALTER TABLE biodiversity.observation_media
               ADD COLUMN IF NOT EXISTS image_data BYTEA,
               ADD COLUMN IF NOT EXISTS mime_type VARCHAR(64)"""
        )
        cur.execute("RELEASE SAVEPOINT sp_obs_media_cols")
    except psycopg.Error:
        cur.execute("ROLLBACK TO SAVEPOINT sp_obs_media_cols")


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
            # Gán giá trị cho row.
            row = dict(zip(cols, cur.fetchone()))

            image_url: str | None = None
            image_bytes = payload.get("image_bytes")
            if image_bytes is not None:
                _ensure_observation_media_columns(cur)
                ext = payload.get("image_ext") or "jpg"
                mime_type = payload.get("image_mime") or "image/jpeg"
                object_key = build_observation_object_key(str(row["id"]), ext)
                cur.execute(
                    """
                    INSERT INTO biodiversity.observation_media
                        (observation_id, object_key, caption, image_data, mime_type)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (row["id"], object_key, None, image_bytes, mime_type),
                )
                image_url = f"/observations/{row['id']}/image"
            elif row.get("scan_id") is not None:
                cur.execute(
                    "SELECT 1 FROM ai_vision.scans WHERE id = %s AND image_data IS NOT NULL",
                    (row["scan_id"],),
                )
                if cur.fetchone() is not None:
                    image_url = f"/scans/{row['scan_id']}/image"

            if image_url is None:
                cur.execute(
                    """SELECT id FROM biodiversity.species_media
                       WHERE species_key = %s ORDER BY created_at DESC LIMIT 1""",
                    (row["species_key"],),
                )
                media_row = cur.fetchone()
                if media_row is not None:
                    image_url = f"/species/{row['species_key']}/media/{media_row[0]}"

            row["image_url"] = image_url
            # Trả kết quả cho nơi gọi hàm.
            return row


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
                SELECT o.id, o.user_id, o.species_key, s.common_name, s.scientific_name,
                       s.distribution_description, o.scan_id,
                       o.latitude, o.longitude, o.observed_at, o.notes,
                       o.visibility, o.status, o.created_at,
                       COALESCE(
                           (SELECT '/observations/' || o.id || '/image'
                            FROM biodiversity.observation_media om
                            WHERE om.observation_id = o.id AND om.image_data IS NOT NULL
                            ORDER BY om.created_at DESC LIMIT 1),
                           (SELECT '/scans/' || o.scan_id || '/image'
                            FROM ai_vision.scans sc
                            WHERE sc.id = o.scan_id AND sc.image_data IS NOT NULL
                            LIMIT 1),
                           (SELECT '/species/' || o.species_key || '/media/' || m.id
                            FROM biodiversity.species_media m
                            WHERE m.species_key = o.species_key
                            ORDER BY m.created_at DESC LIMIT 1)
                       ) AS image_url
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

    obs_payload = payload.model_dump(exclude={"image_base64"})
    if payload.image_base64:
        try:
            image_bytes = decode_base64_image(payload.image_base64)
            if image_bytes is not None:
                ext, mime_type = validate_image_bytes(image_bytes)
                obs_payload["image_bytes"] = image_bytes
                obs_payload["image_ext"] = ext
                obs_payload["image_mime"] = mime_type
        except StorageError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho row.
        row = create_observation(obs_payload)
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


@router.get("/observations/{observation_id}/image")
def get_observation_image(observation_id: uuid.UUID):
    """Phuc vu anh cua observation truc tiep tu PostgreSQL (hoac tu scan goc neu chua co media rieng)."""
    try:
        with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
            cur.execute(
                """SELECT image_data, mime_type
                   FROM biodiversity.observation_media
                   WHERE observation_id = %s AND image_data IS NOT NULL
                   ORDER BY created_at DESC LIMIT 1""",
                (observation_id,),
            )
            row = cur.fetchone()
            if row is None:
                cur.execute(
                    """SELECT sc.image_data, sc.image_mime_type
                       FROM biodiversity.observations o
                       JOIN ai_vision.scans sc ON sc.id = o.scan_id
                       WHERE o.id = %s AND sc.image_data IS NOT NULL""",
                    (observation_id,),
                )
                row = cur.fetchone()
    except psycopg.Error as exc:
        raise _db_error(exc) from exc

    if row is None or row[0] is None:
        raise HTTPException(status_code=404, detail="Observation image not found")

    return Response(
        content=bytes(row[0]),
        media_type=row[1] or "image/jpeg",
        headers={"Cache-Control": "public, max-age=86400"},
    )


@router.patch("/observations/{observation_id}")
def update_observation(
    observation_id: uuid.UUID,
    payload: UpdateObservationRequest,
    principal: dict = Depends(current_principal),
):
    """Cap nhat ghi chu observation cua chinh user."""
    principal_id = uuid.UUID(principal["id"])
    try:
        with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
            cur.execute(
                """
                UPDATE biodiversity.observations
                SET notes = %s, updated_at = now()
                WHERE id = %s AND user_id = %s
                RETURNING id, user_id, species_key, scan_id, latitude, longitude,
                          observed_at, notes, visibility, status, created_at
                """,
                (payload.notes, observation_id, principal_id),
            )
            fetched = cur.fetchone()
            if fetched is None:
                raise HTTPException(status_code=404, detail="Observation not found")
            cols = [d[0] for d in cur.description]
            row = dict(zip(cols, fetched))
    except psycopg.Error as exc:
        raise _db_error(exc) from exc
    return _serialize(row)


@router.delete("/observations/{observation_id}")
def delete_observation(
    observation_id: uuid.UUID,
    principal: dict = Depends(current_principal),
):
    """Xoa observation (va anh/moderation lien quan) thuoc chinh user."""
    principal_id = uuid.UUID(principal["id"])
    try:
        with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT id FROM biodiversity.observations WHERE id = %s AND user_id = %s",
                (observation_id, principal_id),
            )
            if cur.fetchone() is None:
                raise HTTPException(status_code=404, detail="Observation not found")
            cur.execute(
                "DELETE FROM community.journal_entries WHERE observation_id = %s",
                (observation_id,),
            )
            cur.execute(
                "DELETE FROM biodiversity.observation_media WHERE observation_id = %s",
                (observation_id,),
            )
            cur.execute(
                "DELETE FROM biodiversity.moderation_actions WHERE observation_id = %s",
                (observation_id,),
            )
            cur.execute(
                "DELETE FROM biodiversity.observations WHERE id = %s AND user_id = %s RETURNING id",
                (observation_id, principal_id),
            )
            deleted = cur.fetchone()
            if deleted is None:
                raise HTTPException(status_code=404, detail="Observation not found")
    except psycopg.Error as exc:
        raise _db_error(exc) from exc
    return {"deleted": True, "id": str(deleted[0])}
