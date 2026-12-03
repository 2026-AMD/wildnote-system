"""Science moderator/admin APIs for species and observation review."""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: re.
import re
import unicodedata
# Nạp thành phần cần dùng: uuid.
import uuid
# Nạp thành phần cần dùng: datetime.
from datetime import datetime
# Nạp thành phần cần dùng: Any, Literal.
from typing import Any, Literal

# Nạp thành phần cần dùng: psycopg.
import psycopg
# Nạp thành phần cần dùng: APIRouter, Depends, File.
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import Response
# Nạp thành phần cần dùng: BaseModel, ConfigDict, Field.
from pydantic import BaseModel, ConfigDict, Field

# Nạp thành phần cần dùng: current_principal, require_permissions, require_roles.
from app.core.authentication import current_principal, require_permissions, require_roles
# Nạp thành phần cần dùng: get_dsn.
from app.core.config import get_dsn
# Nạp thành phần cần dùng: StorageError, build_species_object_key, decode_base64_image, validate_image_bytes.
from app.core.storage import (
    StorageError,
    build_species_object_key,
    decode_base64_image,
    validate_image_bytes,
)

# Gán giá trị cho router.
router = APIRouter(prefix="/admin", tags=["Admin - Biodiversity"])
# Gán giá trị cho client_router.
client_router = APIRouter(tags=["Species proposals"])


# Định nghĩa hàm _camel và các bước xử lý của hàm.
def _camel(name: str) -> str:
    # Trả kết quả cho nơi gọi hàm.
    return re.sub(r"_([a-z])", lambda m: m.group(1).upper(), name)


# Định nghĩa hàm _record và các bước xử lý của hàm.
def _record(cursor, row) -> dict[str, Any]:
    # Gán giá trị cho result.
    result = {_camel(col.name): value for col, value in zip(cursor.description, row)}
    # Duyệt lần lượt các phần tử qua (key, value).
    for key, value in result.items():
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if isinstance(value, (datetime,)):
            # Gán giá trị cho result[key].
            result[key] = value.isoformat()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        elif isinstance(value, uuid.UUID):
            # Gán giá trị cho result[key].
            result[key] = str(value)
    # Trả kết quả cho nơi gọi hàm.
    return result


# Định nghĩa lớp ProposalRequest để nhóm dữ liệu và hành vi liên quan.
class ProposalRequest(BaseModel):
    # Gán giá trị cho model_config.
    model_config = ConfigDict(populate_by_name=True)
    # Gán giá trị cho speciesKey.
    speciesKey: str | None = Field(default=None, alias="speciesKey", max_length=120)
    # Gán giá trị cho commonName.
    commonName: str = Field(alias="commonName", min_length=1, max_length=255)
    # Gán giá trị cho scientificName.
    scientificName: str | None = Field(default=None, alias="scientificName", max_length=255)
    # Gán giá trị cho description.
    description: str | None = None
    # Gán giá trị cho habitatDescription.
    habitatDescription: str | None = Field(default=None, alias="habitatDescription")
    # Gán giá trị cho distributionDescription.
    distributionDescription: str | None = Field(default=None, alias="distributionDescription")
    # Gán giá trị cho imageBase64.
    imageBase64: str | None = Field(default=None, alias="imageBase64")


# Định nghĩa lớp ObservationReviewRequest để nhóm dữ liệu và hành vi liên quan.
class ObservationReviewRequest(BaseModel):
    # Gán giá trị cho status.
    status: Literal["approved", "rejected", "pending"]
    # Gán giá trị cho reason.
    reason: str | None = Field(default=None, max_length=2000)


# Định nghĩa lớp ProposalReviewRequest để nhóm dữ liệu và hành vi liên quan.
class ProposalReviewRequest(BaseModel):
    # Gán giá trị cho status.
    status: Literal["approved", "rejected", "pending"]
    # Gán giá trị cho speciesKey.
    speciesKey: str | None = Field(default=None, alias="speciesKey", max_length=120)
    # Gán giá trị cho reviewNotes.
    reviewNotes: str | None = Field(default=None, alias="reviewNotes", max_length=2000)


# Định nghĩa lớp SpeciesUpdateRequest để nhóm dữ liệu và hành vi liên quan.
class SpeciesUpdateRequest(BaseModel):
    # Gán giá trị cho model_config.
    model_config = ConfigDict(populate_by_name=True)
    # Gán giá trị cho commonName.
    commonName: str | None = Field(default=None, alias="commonName", max_length=255)
    # Gán giá trị cho scientificName.
    scientificName: str | None = Field(default=None, alias="scientificName", max_length=255)
    # Gán giá trị cho localName.
    localName: str | None = Field(default=None, alias="localName", max_length=255)
    # Gán giá trị cho colorDescription.
    colorDescription: str | None = Field(default=None, alias="colorDescription")
    # Gán giá trị cho colorHex.
    colorHex: str | None = Field(default=None, alias="colorHex", pattern=r"^(#[0-9A-Fa-f]{6})?$")
    # Gán giá trị cho habitatDescription.
    habitatDescription: str | None = Field(default=None, alias="habitatDescription")
    # Gán giá trị cho distributionDescription.
    distributionDescription: str | None = Field(default=None, alias="distributionDescription")
    # Gán giá trị cho imageBase64.
    imageBase64: str | None = Field(default=None, alias="imageBase64")
    # Gán giá trị cho warningText.
    warningText: str | None = Field(default=None, alias="warningText")
    # Gán giá trị cho description.
    description: str | None = None
    # Gán giá trị cho conservationStatus.
    conservationStatus: str | None = Field(default=None, alias="conservationStatus", max_length=30)


# Định nghĩa lớp SpeciesCreateRequest để nhóm dữ liệu và hành vi liên quan.
class SpeciesCreateRequest(BaseModel):
    # Gán giá trị cho model_config.
    model_config = ConfigDict(populate_by_name=True)
    # Gán giá trị cho speciesKey.
    speciesKey: str = Field(alias="speciesKey", min_length=1, max_length=120, pattern=r"^[a-z0-9\-_]+$")
    # Gán giá trị cho commonName.
    commonName: str = Field(alias="commonName", min_length=1, max_length=255)
    # Gán giá trị cho scientificName.
    scientificName: str | None = Field(default=None, alias="scientificName", max_length=255)
    # Gán giá trị cho localName.
    localName: str | None = Field(default=None, alias="localName", max_length=255)
    # Gán giá trị cho colorDescription.
    colorDescription: str | None = Field(default=None, alias="colorDescription")
    # Gán giá trị cho colorHex.
    colorHex: str | None = Field(default=None, alias="colorHex", pattern=r"^(#[0-9A-Fa-f]{6})?$")
    # Gán giá trị cho habitatDescription.
    habitatDescription: str | None = Field(default=None, alias="habitatDescription")
    # Gán giá trị cho distributionDescription.
    distributionDescription: str | None = Field(default=None, alias="distributionDescription")
    # Gán giá trị cho imageBase64.
    imageBase64: str | None = Field(default=None, alias="imageBase64")
    # Gán giá trị cho warningText.
    warningText: str | None = Field(default=None, alias="warningText")
    # Gán giá trị cho description.
    description: str | None = None
    # Gán giá trị cho conservationStatus.
    conservationStatus: str | None = Field(default=None, alias="conservationStatus", max_length=30)


# Định nghĩa lớp SpeciesMediaRequest để nhóm dữ liệu và hành vi liên quan.
class SpeciesMediaRequest(BaseModel):
    # Gán giá trị cho model_config.
    model_config = ConfigDict(populate_by_name=True)
    # Gán giá trị cho objectKey.
    objectKey: str = Field(alias="objectKey", min_length=1, max_length=1000)
    # Gán giá trị cho altText.
    altText: str | None = Field(default=None, alias="altText", max_length=500)
    # Gán giá trị cho photographer.
    photographer: str | None = Field(default=None, alias="photographer", max_length=255)
    # Gán giá trị cho licenseName.
    licenseName: str | None = Field(default=None, alias="licenseName", max_length=100)


# Gán giá trị cho _MEDIA_COLUMNS.
_MEDIA_COLUMNS = "id,object_key,alt_text,photographer,license_name,created_at"
# Gán giá trị cho _COLOR_MIGRATION_DETAIL.
_COLOR_MIGRATION_DETAIL = (
    "Species colors are not enabled in the database. Apply "
    "infrastructure/postgres/sql/08_species_color_hex.sql as the database owner."
)


# Định nghĩa hàm _has_color_hex_column và các bước xử lý của hàm.
def _has_color_hex_column(cur) -> bool:
    # Gọi cur.execute để thực hiện bước xử lý.
    cur.execute(
        """SELECT EXISTS (
               SELECT 1 FROM information_schema.columns
               WHERE table_schema='biodiversity'
                 AND table_name='species'
                 AND column_name='color_hex'
           )"""
    )
    if cur.fetchone()[0]:
        return True
    try:
        cur.execute("SAVEPOINT sp_color_hex")
        cur.execute("ALTER TABLE biodiversity.species ADD COLUMN IF NOT EXISTS color_hex VARCHAR(7)")
        cur.execute("RELEASE SAVEPOINT sp_color_hex")
        return True
    except psycopg.Error:
        cur.execute("ROLLBACK TO SAVEPOINT sp_color_hex")
        return False


# Định nghĩa hàm _ensure_media_binary_columns và các bước xử lý của hàm.
def _ensure_media_binary_columns(cur) -> None:
    """Dam bao bang biodiversity.species_media da co cot image_data va mime_type."""
    cur.execute(
        """SELECT count(*) FROM information_schema.columns
           WHERE table_schema='biodiversity'
             AND table_name='species_media'
             AND column_name IN ('image_data', 'mime_type')"""
    )
    if cur.fetchone()[0] >= 2:
        return
    try:
        cur.execute("SAVEPOINT sp_species_media_cols")
        cur.execute(
            """ALTER TABLE biodiversity.species_media
               ADD COLUMN IF NOT EXISTS image_data BYTEA,
               ADD COLUMN IF NOT EXISTS mime_type VARCHAR(64)"""
        )
        cur.execute("RELEASE SAVEPOINT sp_species_media_cols")
    except psycopg.Error:
        cur.execute("ROLLBACK TO SAVEPOINT sp_species_media_cols")


# Định nghĩa hàm media_public_url và các bước xử lý của hàm.
def media_public_url(species_key: str, media_id: Any) -> str:
    """URL cong khai (relative den gateway) ma client/app/website dung de hinh.

    Relative vi gateway (port 8000) la diem vao duy nhat — host tu tinh ben client.
    """
    # Trả kết quả cho nơi gọi hàm.
    return f"/species/{species_key}/media/{media_id}"


# Định nghĩa hàm _media_record và các bước xử lý của hàm.
def _media_record(cursor, species_key: str, row) -> dict[str, Any]:
    """Dong species_media kem imageUrl de admin ngay xem duoc anh."""
    # Gán giá trị cho item.
    item = _record(cursor, row)
    # Gán giá trị cho item['imageUrl'].
    item["imageUrl"] = media_public_url(species_key, item.get("id"))
    # Trả kết quả cho nơi gọi hàm.
    return item


@router.get("/dashboard")
def dashboard(_: dict[str, Any] = Depends(require_permissions(
    "biodiversity.observations.review",
    "biodiversity.species.create",
    "biodiversity.species.update",
    "biodiversity.media.manage",
))):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("SELECT count(*) FROM biodiversity.species")
        # Gán giá trị cho species.
        species = cur.fetchone()[0]
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("SELECT count(*) FROM biodiversity.observations")
        # Gán giá trị cho observations_total.
        observations_total = cur.fetchone()[0]
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("SELECT count(*) FROM biodiversity.observations WHERE status = 'pending'")
        # Gán giá trị cho pending_observations.
        pending_observations = cur.fetchone()[0]
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("SELECT count(*) FROM biodiversity.species_proposals WHERE status = 'pending'")
        # Gán giá trị cho pending_proposals.
        pending_proposals = cur.fetchone()[0]
    # Trả kết quả cho nơi gọi hàm.
    return {"speciesCount": species, "observationTotal": observations_total, "pendingObservations": pending_observations, "pendingSpeciesProposals": pending_proposals}


@router.get("/observations")
def list_observations(
    review_status: str = Query(default="pending", alias="status", pattern="^(all|pending|approved|rejected)$"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: dict[str, Any] = Depends(require_permissions("biodiversity.observations.review")),
):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        where = "" if review_status == "all" else "WHERE o.status=%s"
        params = () if review_status == "all" else (review_status,)
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            f"""SELECT o.id,o.user_id,o.species_key,s.common_name,s.scientific_name,
                      o.latitude,o.longitude,o.scan_id,sc.match_score,
                      o.observed_at,o.notes,o.visibility,o.status,o.created_at,
                      COALESCE(
                          (SELECT '/observations/' || o.id || '/image'
                           FROM biodiversity.observation_media om
                           WHERE om.observation_id=o.id AND om.image_data IS NOT NULL
                           ORDER BY om.created_at DESC LIMIT 1),
                          (SELECT '/scans/' || o.scan_id || '/image'
                           FROM ai_vision.scans sc2
                           WHERE sc2.id=o.scan_id AND sc2.image_data IS NOT NULL
                           LIMIT 1),
                          (SELECT '/species/' || o.species_key || '/media/' || m.id
                           FROM biodiversity.species_media m
                           WHERE m.species_key=o.species_key
                           ORDER BY m.created_at DESC LIMIT 1)
                      ) AS image_url
               FROM biodiversity.observations o
               LEFT JOIN biodiversity.species s ON s.species_key=o.species_key
               LEFT JOIN ai_vision.scans sc ON sc.id=o.scan_id
               {where} ORDER BY o.created_at DESC LIMIT %s OFFSET %s""",
            (*params, limit, offset),
        )
        # Gán giá trị cho items.
        items = [_record(cur, row) for row in cur.fetchall()]
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            "SELECT count(*) FROM biodiversity.observations" + ("" if review_status == "all" else " WHERE status=%s"),
            params,
        )
        # Gán giá trị cho total.
        total = cur.fetchone()[0]
    # Trả kết quả cho nơi gọi hàm.
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.patch("/observations/{observation_id}/review")
def review_observation(
    observation_id: uuid.UUID,
    body: ObservationReviewRequest,
    principal: dict[str, Any] = Depends(require_permissions("biodiversity.observations.review")),
):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            "UPDATE biodiversity.observations SET status=%s, updated_at=now() WHERE id=%s RETURNING id,status",
            (body.status, observation_id),
        )
        # Gán giá trị cho row.
        row = cur.fetchone()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if row is None:
            # Báo lỗi để nơi gọi xử lý.
            raise HTTPException(status_code=404, detail="Observation not found")
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            "INSERT INTO biodiversity.moderation_actions (observation_id,moderator_user_id,action,reason) VALUES (%s,%s,%s,%s)",
            (observation_id, uuid.UUID(principal["id"]), body.status, body.reason),
        )
    # Trả kết quả cho nơi gọi hàm.
    return {"observationId": str(row[0]), "status": row[1], "reviewedBy": principal["id"]}


@router.get("/species")
def admin_species(
    q: str | None = None,
    threatened: bool = False,
    missingImages: bool = False,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: dict[str, Any] = Depends(require_permissions(
        "biodiversity.species.create",
        "biodiversity.species.update",
        "biodiversity.species.approve",
        "biodiversity.media.manage",
    )),
):
    # cover_media_id = anh moi nhat de admin xem thumbnail ngay trong danh sach
    select = """SELECT s.species_key,s.common_name,s.scientific_name,s.local_name,s.color_description,
                       to_jsonb(s)->>'color_hex' AS color_hex,
                       s.habitat_description,s.distribution_description,s.warning_text,s.description,
                       s.conservation_status,s.updated_at,
                       (SELECT count(*) FROM biodiversity.observations o
                        WHERE o.species_key=s.species_key) AS observation_count,
                       (SELECT m.id FROM biodiversity.species_media m
                        WHERE m.species_key=s.species_key ORDER BY m.created_at DESC LIMIT 1) AS cover_media_id
                FROM biodiversity.species s"""
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        # Gán giá trị cho filters.
        filters = []
        # Gán giá trị cho params.
        params: list[Any] = []
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if q:
            # Gọi filters.append để thực hiện bước xử lý.
            filters.append("(s.common_name ILIKE %s OR s.scientific_name ILIKE %s OR s.species_key ILIKE %s)")
            # Gán giá trị cho search.
            search = f"%{q.strip()}%"
            # Gọi params.extend để thực hiện bước xử lý.
            params.extend((search, search, search))
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if threatened:
            # Gọi filters.append để thực hiện bước xử lý.
            filters.append("s.conservation_status IN ('VU', 'EN', 'CR')")
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if missingImages:
            # Gọi filters.append để thực hiện bước xử lý.
            filters.append("NOT EXISTS (SELECT 1 FROM biodiversity.species_media m WHERE m.species_key=s.species_key)")
        # Gán giá trị cho where.
        where = " WHERE " + " AND ".join(filters) if filters else ""
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            select + where + " ORDER BY s.common_name LIMIT %s OFFSET %s",
            (*params, limit, offset),
        )
        # Gán giá trị cho items.
        items = []
        # Duyệt lần lượt các phần tử qua row.
        for row in cur.fetchall():
            # Gán giá trị cho item.
            item = _record(cur, row)
            # Gán giá trị cho cover_id.
            cover_id = item.pop("coverMediaId", None)
            # Gán giá trị cho item['imageUrl'].
            item["imageUrl"] = media_public_url(item["speciesKey"], cover_id) if cover_id else None
            # Gọi items.append để thực hiện bước xử lý.
            items.append(item)
        # Gán giá trị cho count_filters.
        count_filters = []
        # Gán giá trị cho count_params.
        count_params: list[Any] = []
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if q:
            # Gọi count_filters.append để thực hiện bước xử lý.
            count_filters.append("(common_name ILIKE %s OR scientific_name ILIKE %s OR species_key ILIKE %s)")
            # Gán giá trị cho search.
            search = f"%{q.strip()}%"
            # Gọi count_params.extend để thực hiện bước xử lý.
            count_params.extend((search, search, search))
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if threatened:
            # Gọi count_filters.append để thực hiện bước xử lý.
            count_filters.append("conservation_status IN ('VU', 'EN', 'CR')")
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if missingImages:
            # Gọi count_filters.append để thực hiện bước xử lý.
            count_filters.append("NOT EXISTS (SELECT 1 FROM biodiversity.species_media m WHERE m.species_key=species.species_key)")
        # Gán giá trị cho count_where.
        count_where = " WHERE " + " AND ".join(count_filters) if count_filters else ""
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("SELECT count(*) FROM biodiversity.species" + count_where, count_params)
        # Gán giá trị cho total.
        total = cur.fetchone()[0]
    # Trả kết quả cho nơi gọi hàm.
    return {"items": items, "count": len(items), "total": total, "limit": limit, "offset": offset}


@router.put("/species/{species_key}")
def update_species(
    species_key: str,
    body: SpeciesUpdateRequest,
    _: dict[str, Any] = Depends(require_permissions("biodiversity.species.update")),
):
    # Gán giá trị cho columns.
    columns = {
        "commonName": "common_name", "scientificName": "scientific_name", "localName": "local_name",
        "colorDescription": "color_description", "colorHex": "color_hex", "habitatDescription": "habitat_description",
        "distributionDescription": "distribution_description", "warningText": "warning_text",
        "description": "description", "conservationStatus": "conservation_status",
    }
    # Gán giá trị cho values.
    values = {columns[key]: value for key, value in body.model_dump(exclude_unset=True, by_alias=True).items()}
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if "color_hex" in values and not _has_color_hex_column(cur):
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if values["color_hex"] is not None:
                # Báo lỗi để nơi gọi xử lý.
                raise HTTPException(status_code=503, detail=_COLOR_MIGRATION_DETAIL)
            # Gọi values.pop để thực hiện bước xử lý.
            values.pop("color_hex")
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if not values:
            # Báo lỗi để nơi gọi xử lý.
            raise HTTPException(status_code=422, detail="At least one field is required")
        # Gán giá trị cho assignments.
        assignments = ", ".join(f"{column}=%({column})s" for column in values)
        # Gán giá trị cho values['species_key'].
        values["species_key"] = species_key
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            f"UPDATE biodiversity.species SET {assignments}, updated_at=now() WHERE species_key=%(species_key)s RETURNING species_key,common_name,scientific_name,local_name,color_description,habitat_description,distribution_description,warning_text,description,conservation_status",
            values,
        )
        # Gán giá trị cho row.
        row = cur.fetchone()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if row is None:
            # Báo lỗi để nơi gọi xử lý.
            raise HTTPException(status_code=404, detail="Species not found")
        # Trả kết quả cho nơi gọi hàm.
        return _record(cur, row)


@router.post("/species", status_code=status.HTTP_201_CREATED)
def create_species(
    body: SpeciesCreateRequest,
    _: dict[str, Any] = Depends(require_permissions("biodiversity.species.create")),
):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        # Gán giá trị cho has_color_column.
        has_color_column = _has_color_hex_column(cur)
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if body.colorHex is not None and not has_color_column:
            # Báo lỗi để nơi gọi xử lý.
            raise HTTPException(status_code=503, detail=_COLOR_MIGRATION_DETAIL)
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if not has_color_column:
            # Gọi cur.execute để thực hiện bước xử lý.
            cur.execute(
                """INSERT INTO biodiversity.species
                   (species_key,common_name,scientific_name,local_name,color_description,
                    habitat_description,distribution_description,warning_text,description,conservation_status)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                   RETURNING species_key,common_name,scientific_name,local_name,color_description,
                             habitat_description,distribution_description,warning_text,description,conservation_status""",
                (
                    body.speciesKey.strip(), body.commonName.strip(), body.scientificName,
                    body.localName, body.colorDescription, body.habitatDescription,
                    body.distributionDescription, body.warningText, body.description,
                    body.conservationStatus,
                ),
            )
            # Trả kết quả cho nơi gọi hàm.
            return _record(cur, cur.fetchone())
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            """INSERT INTO biodiversity.species
               (species_key,common_name,scientific_name,local_name,color_description,color_hex,
                habitat_description,distribution_description,warning_text,description,conservation_status)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
               RETURNING species_key,common_name,scientific_name,local_name,color_description,color_hex,
                         habitat_description,distribution_description,warning_text,description,conservation_status""",
            (
                body.speciesKey.strip(), body.commonName.strip(), body.scientificName,
                body.localName, body.colorDescription, body.colorHex, body.habitatDescription,
                body.distributionDescription, body.warningText, body.description,
                body.conservationStatus,
            ),
        )
        # Gán giá trị cho row.
        row = cur.fetchone()
        # Trả kết quả cho nơi gọi hàm.
        return _record(cur, row)


# Gán giá trị cho _SPECIES_COLUMNS.
_SPECIES_COLUMNS = (
    "s.species_key,s.common_name,s.scientific_name,s.local_name,s.color_description,"
    "to_jsonb(s)->>'color_hex' AS color_hex,"
    "habitat_description,distribution_description,warning_text,description,conservation_status"
)


@router.get("/species/{species_key}")
def species_admin_detail(
    species_key: str,
    _: dict[str, Any] = Depends(require_permissions(
        "biodiversity.species.create",
        "biodiversity.species.update",
        "biodiversity.species.approve",
        "biodiversity.media.manage",
    )),
):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(f"SELECT {_SPECIES_COLUMNS} FROM biodiversity.species AS s WHERE s.species_key=%s", (species_key,))
        # Gán giá trị cho row.
        row = cur.fetchone()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if row is None:
            # Báo lỗi để nơi gọi xử lý.
            raise HTTPException(status_code=404, detail="Species not found")
        # Gán giá trị cho species.
        species = _record(cur, row)
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            """SELECT id,object_key,alt_text,photographer,license_name,created_at
               FROM biodiversity.species_media WHERE species_key=%s ORDER BY created_at DESC""",
            (species_key,),
        )
        # Gán giá trị cho species['media'].
        species["media"] = [_media_record(cur, species_key, media_row) for media_row in cur.fetchall()]
        # imageUrl = anh dai dien (moi nhat) de admin + client dung chung
        species["imageUrl"] = species["media"][0]["imageUrl"] if species["media"] else None
    # Trả kết quả cho nơi gọi hàm.
    return species


@router.post("/species/{species_key}/media/upload", status_code=status.HTTP_201_CREATED)
async def upload_species_media(
    species_key: str,
    file: UploadFile = File(..., description="jpg/png/webp/gif, toi da 10MB"),
    altText: str | None = Form(default=None),
    photographer: str | None = Form(default=None),
    licenseName: str | None = Form(default=None),
    _: dict[str, Any] = Depends(require_permissions("biodiversity.media.manage")),
):
    """Upload file anh tham chieu cho 1 loai va luu truc tiep vao PostgreSQL."""
    # Gán giá trị cho data.
    data = await file.read()
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho ext, mime_type.
        ext, mime_type = validate_image_bytes(data)
        # Gán giá trị cho object_key.
        object_key = build_species_object_key(species_key, ext)
    except StorageError as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("SELECT species_key FROM biodiversity.species WHERE species_key=%s", (species_key,))
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if cur.fetchone() is None:
            # Báo lỗi để nơi gọi xử lý.
            raise HTTPException(status_code=404, detail="Species not found")
        _ensure_media_binary_columns(cur)
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            """INSERT INTO biodiversity.species_media
               (species_key,object_key,alt_text,photographer,license_name,image_data,mime_type)
               VALUES (%s,%s,%s,%s,%s,%s,%s)
               RETURNING id,object_key,alt_text,photographer,license_name,created_at""",
            (species_key, object_key, altText, photographer, licenseName, data, mime_type),
        )
        # Gán giá trị cho row.
        row = cur.fetchone()
        # Gán giá trị cho media.
        media = _media_record(cur, species_key, row)
    # Trả kết quả cho nơi gọi hàm.
    return media


@router.post("/species/{species_key}/media", status_code=status.HTTP_201_CREATED)
def add_species_media(
    species_key: str,
    body: SpeciesMediaRequest,
    _: dict[str, Any] = Depends(require_permissions("biodiversity.media.manage")),
):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("SELECT species_key FROM biodiversity.species WHERE species_key=%s", (species_key,))
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if cur.fetchone() is None:
            # Báo lỗi để nơi gọi xử lý.
            raise HTTPException(status_code=404, detail="Species not found")
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            """INSERT INTO biodiversity.species_media (species_key,object_key,alt_text,photographer,license_name)
               VALUES (%s,%s,%s,%s,%s)
               RETURNING id,object_key,alt_text,photographer,license_name,created_at""",
            (species_key, body.objectKey.strip(), body.altText, body.photographer, body.licenseName),
        )
        # Gán giá trị cho row.
        row = cur.fetchone()
        # Trả kết quả cho nơi gọi hàm.
        return _media_record(cur, species_key, row)


@router.delete("/species/{species_key}/media/{media_id}")
def delete_species_media(
    species_key: str,
    media_id: uuid.UUID,
    _: dict[str, Any] = Depends(require_permissions("biodiversity.media.manage")),
):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            "DELETE FROM biodiversity.species_media WHERE id=%s AND species_key=%s RETURNING id",
            (media_id, species_key),
        )
        # Gán giá trị cho row.
        row = cur.fetchone()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if row is None:
            # Báo lỗi để nơi gọi xử lý.
            raise HTTPException(status_code=404, detail="Media not found")
    # Trả kết quả cho nơi gọi hàm.
    return {"deleted": True, "id": str(row[0])}


@router.get("/observations/{observation_id}")
def observation_detail(
    observation_id: uuid.UUID,
    _: dict[str, Any] = Depends(require_permissions("biodiversity.observations.review")),
):
    """Inspection view: photo media + GPS + AI Vision cosine similarity results."""
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            """SELECT o.id,o.user_id,o.species_key,s.common_name,s.scientific_name,
                      o.latitude,o.longitude,o.observed_at,o.notes,o.visibility,o.status,
                      o.scan_id,o.created_at
               FROM biodiversity.observations o
               LEFT JOIN biodiversity.species s ON s.species_key=o.species_key
               WHERE o.id=%s""",
            (observation_id,),
        )
        # Gán giá trị cho row.
        row = cur.fetchone()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if row is None:
            # Báo lỗi để nơi gọi xử lý.
            raise HTTPException(status_code=404, detail="Observation not found")
        # Gán giá trị cho observation.
        observation = _record(cur, row)

        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            """SELECT id,object_key,caption,created_at
               FROM biodiversity.observation_media
               WHERE observation_id=%s AND image_data IS NOT NULL
               ORDER BY created_at""",
            (observation_id,),
        )
        # Gán giá trị cho observation['media'].
        observation["media"] = [
            {**_record(cur, media_row), "imageUrl": f"/observations/{observation_id}/image"}
            for media_row in cur.fetchall()
        ]

        # Gán giá trị cho scan_id.
        scan_id = observation.get("scanId")
        # Gán giá trị cho observation['scan'].
        observation["scan"] = None
        # Gán giá trị cho observation['predictions'].
        observation["predictions"] = []
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if scan_id:
            # Gọi cur.execute để thực hiện bước xử lý.
            cur.execute(
                """SELECT id,image_object_key,status,model_version,selected_species_key,
                          match_score,created_at,completed_at
                   FROM ai_vision.scans WHERE id=%s""",
                (scan_id,),
            )
            # Gán giá trị cho scan_row.
            scan_row = cur.fetchone()
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if scan_row is not None:
                # Gán giá trị cho observation['scan'].
                scan_item = _record(cur, scan_row)
                scan_item["imageUrl"] = f"/scans/{scan_id}/image"
                observation["scan"] = scan_item
                # Gọi cur.execute để thực hiện bước xử lý.
                cur.execute(
                    """SELECT species_key,similarity_score,model_version,created_at
                       FROM ai_vision.scan_predictions WHERE scan_id=%s
                       ORDER BY similarity_score DESC LIMIT 10""",
                    (scan_id,),
                )
                # Gán giá trị cho observation['predictions'].
                observation["predictions"] = [_record(cur, pred_row) for pred_row in cur.fetchall()]
    # Trả kết quả cho nơi gọi hàm.
    return observation


@router.delete("/species/{species_key}")
def delete_species(
    species_key: str,
    _: dict[str, Any] = Depends(require_permissions("biodiversity.species.update", "biodiversity.species.create")),
):
    """Remove a catalogue record (client content configuration).

    Blocked with409 while field observations still reference the species;
    reference images are removed together with the record.
    """
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("SELECT species_key FROM biodiversity.species WHERE species_key=%s", (species_key,))
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if cur.fetchone() is None:
            # Báo lỗi để nơi gọi xử lý.
            raise HTTPException(status_code=404, detail="Species not found")
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("SELECT count(*) FROM biodiversity.observations WHERE species_key=%s", (species_key,))
        # Gán giá trị cho observations.
        observations = cur.fetchone()[0]
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if observations:
            # Báo lỗi để nơi gọi xử lý.
            raise HTTPException(
                status_code=409,
                detail=f"Cannot delete: {observations} field observation(s) still reference this species.",
            )
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("DELETE FROM biodiversity.species_media WHERE species_key=%s", (species_key,))
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            "DELETE FROM biodiversity.species WHERE species_key=%s RETURNING species_key",
            (species_key,),
        )
        # Gán giá trị cho row.
        row = cur.fetchone()
    # Trả kết quả cho nơi gọi hàm.
    return {"deleted": True, "speciesKey": row[0]}


def _slugify_species_key(text: str | None, fallback_id: uuid.UUID) -> str:
    if text:
        ascii_text = unicodedata.normalize("NFKD", text.replace("đ", "d").replace("Đ", "d")).encode("ascii", "ignore").decode("ascii")
        slug = re.sub(r"[^a-z0-9\-_]+", "_", ascii_text.lower()).strip("_-")
        if slug:
            return slug[:120]
    return f"species_{str(fallback_id).replace('-', '')[:12]}"


def _ensure_proposal_image_column(cur) -> bool:
    cur.execute(
        """SELECT count(*) FROM information_schema.columns
           WHERE table_schema='biodiversity'
             AND table_name='species_proposals'
             AND column_name IN ('image_object_key', 'image_data', 'image_mime_type')"""
    )
    if cur.fetchone()[0] >= 3:
        return True
    try:
        cur.execute("SAVEPOINT sp_proposal_image")
        cur.execute(
            """ALTER TABLE biodiversity.species_proposals
               ADD COLUMN IF NOT EXISTS image_object_key TEXT,
               ADD COLUMN IF NOT EXISTS image_data BYTEA,
               ADD COLUMN IF NOT EXISTS image_mime_type VARCHAR(64)"""
        )
        cur.execute("RELEASE SAVEPOINT sp_proposal_image")
        return True
    except psycopg.Error:
        cur.execute("ROLLBACK TO SAVEPOINT sp_proposal_image")
        return False


@client_router.get("/species-proposals/{proposal_id}/image")
def get_species_proposal_image(proposal_id: uuid.UUID):
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        _ensure_proposal_image_column(cur)
        cur.execute(
            "SELECT image_data, image_mime_type, image_object_key FROM biodiversity.species_proposals WHERE id=%s",
            (proposal_id,),
        )
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise HTTPException(status_code=404, detail="Proposal image not found")
        image_bytes, image_mime = bytes(row[0]), row[1]
    return Response(
        content=image_bytes,
        media_type=image_mime or "image/jpeg",
        headers={"Cache-Control": "public, max-age=3600"},
    )


@client_router.get("/species-proposals/mine")
def list_my_species_proposals(
    principal: dict[str, Any] = Depends(current_principal),
):
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        _ensure_proposal_image_column(cur)
        cur.execute(
            """SELECT sp.id,sp.proposed_by,sp.suggested_species_key,sp.common_name,sp.scientific_name,sp.description,
                      sp.habitat_description,sp.distribution_description,sp.status,sp.review_notes,sp.created_at,
                      CASE
                        WHEN sp.image_data IS NOT NULL THEN '/species-proposals/' || sp.id || '/image?v=' || COALESCE(extract(epoch from sp.updated_at)::bigint::text, '1')
                        ELSE (SELECT '/species/' || sp.suggested_species_key || '/media/' || m.id
                              FROM biodiversity.species_media m
                              WHERE m.species_key=sp.suggested_species_key
                              ORDER BY m.created_at DESC LIMIT 1)
                      END AS image_url
               FROM biodiversity.species_proposals sp
               WHERE sp.proposed_by=%s
               ORDER BY sp.created_at DESC LIMIT 100""",
            (principal["id"],),
        )
        items = [_record(cur, row) for row in cur.fetchall()]
    return {"items": items, "count": len(items)}


@client_router.post("/species-proposals", status_code=status.HTTP_201_CREATED)
def submit_species_proposal(
    body: ProposalRequest,
    principal: dict[str, Any] = Depends(current_principal),
):
    clean_common = body.commonName.strip()
    suggested_key = (body.speciesKey or "").strip() or None
    if not suggested_key:
        ascii_text = unicodedata.normalize("NFKD", clean_common.replace("đ", "d").replace("Đ", "d")).encode("ascii", "ignore").decode("ascii")
        suggested_key = re.sub(r"[^a-z0-9\-_]+", "_", ascii_text.lower()).strip("_-")[:120] or None

    try:
        image_bytes = decode_base64_image(body.imageBase64)
        saved_object_key: str | None = None
        image_mime: str | None = None
        if image_bytes is not None:
            ext, image_mime = validate_image_bytes(image_bytes)
            saved_object_key = build_species_object_key(suggested_key or "proposal", ext)
    except StorageError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        _ensure_proposal_image_column(cur)
        cur.execute(
            """SELECT id,status,created_at,image_object_key,(image_data IS NOT NULL) AS has_image
               FROM biodiversity.species_proposals
               WHERE proposed_by=%s AND lower(common_name)=lower(%s) AND status='pending'
               ORDER BY created_at DESC LIMIT 1""",
            (principal["id"], clean_common),
        )
        existing = cur.fetchone()
        if existing is not None:
            if image_bytes is not None:
                cur.execute(
                    """UPDATE biodiversity.species_proposals
                       SET image_object_key=%s, image_data=%s, image_mime_type=%s, updated_at=now()
                       WHERE id=%s RETURNING id,status,created_at""",
                    (saved_object_key, image_bytes, image_mime, existing[0]),
                )
                rec = _record(cur, cur.fetchone())
                rec["imageUrl"] = f"/species-proposals/{rec['id']}/image"
                return rec
            rec = _record(cur, existing[:3])
            if existing[3] or existing[4]:
                rec["imageUrl"] = f"/species-proposals/{rec['id']}/image"
            return rec
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            """INSERT INTO biodiversity.species_proposals
               (proposed_by,suggested_species_key,common_name,scientific_name,description,habitat_description,distribution_description,image_object_key,image_data,image_mime_type)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id,status,created_at""",
            (principal["id"], suggested_key, clean_common, body.scientificName,
             body.description, body.habitatDescription, body.distributionDescription,
             saved_object_key, image_bytes, image_mime),
        )
        rec = _record(cur, cur.fetchone())
        if image_bytes is not None:
            rec["imageUrl"] = f"/species-proposals/{rec['id']}/image"
        return rec


@router.get("/species-proposals")
def list_species_proposals(
    proposal_status: str = Query(default="pending", alias="status", pattern="^(all|pending|approved|rejected)$"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: dict[str, Any] = Depends(require_permissions(
        "biodiversity.species.approve",
        "biodiversity.observations.review",
        "moderation.review",
    )),
):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        _ensure_proposal_image_column(cur)
        where = "" if proposal_status == "all" else "WHERE sp.status=%s"
        params = () if proposal_status == "all" else (proposal_status,)
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            f"""SELECT sp.id,sp.proposed_by,sp.suggested_species_key,sp.common_name,sp.scientific_name,sp.description,
                      sp.habitat_description,sp.distribution_description,sp.status,sp.review_notes,sp.created_at,
                      CASE
                        WHEN sp.image_data IS NOT NULL THEN '/species-proposals/' || sp.id || '/image?v=' || COALESCE(extract(epoch from sp.updated_at)::bigint::text, '1')
                        ELSE (SELECT '/species/' || sp.suggested_species_key || '/media/' || m.id
                              FROM biodiversity.species_media m
                              WHERE m.species_key=sp.suggested_species_key
                              ORDER BY m.created_at DESC LIMIT 1)
                      END AS image_url
               FROM biodiversity.species_proposals sp {where} ORDER BY sp.created_at DESC LIMIT %s OFFSET %s""",
            (*params, limit, offset),
        )
        # Gán giá trị cho items.
        items = [_record(cur, row) for row in cur.fetchall()]
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            "SELECT count(*) FROM biodiversity.species_proposals" + ("" if proposal_status == "all" else " WHERE status=%s"),
            params,
        )
        # Gán giá trị cho total.
        total = cur.fetchone()[0]
    # Trả kết quả cho nơi gọi hàm.
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.patch("/species-proposals/{proposal_id}/review")
def review_species_proposal(
    proposal_id: uuid.UUID,
    body: ProposalReviewRequest,
    principal: dict[str, Any] = Depends(require_permissions(
        "biodiversity.species.approve",
        "biodiversity.observations.review",
        "moderation.review",
    )),
):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        _ensure_proposal_image_column(cur)
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            """SELECT suggested_species_key,common_name,scientific_name,description,habitat_description,distribution_description,image_object_key,image_data,image_mime_type
               FROM biodiversity.species_proposals WHERE id=%s FOR UPDATE""",
            (proposal_id,),
        )
        # Gán giá trị cho proposal.
        proposal = cur.fetchone()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if proposal is None:
            # Báo lỗi để nơi gọi xử lý.
            raise HTTPException(status_code=404, detail="Species proposal not found")
        suggested_key, common_name, scientific_name, description, habitat_description, distribution_description, image_object_key, image_data, image_mime_type = proposal
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if body.status == "approved":
            resolved_key = (body.speciesKey or "").strip() or (suggested_key or "").strip() or _slugify_species_key(common_name, proposal_id)
            # Gọi cur.execute để thực hiện bước xử lý.
            cur.execute(
                """INSERT INTO biodiversity.species
                   (species_key,common_name,scientific_name,description,habitat_description,distribution_description)
                   VALUES (%s,%s,%s,%s,%s,%s)
                   ON CONFLICT (species_key) DO UPDATE SET common_name=EXCLUDED.common_name,
                     scientific_name=COALESCE(EXCLUDED.scientific_name, biodiversity.species.scientific_name),
                     description=COALESCE(EXCLUDED.description, biodiversity.species.description),
                     habitat_description=COALESCE(EXCLUDED.habitat_description, biodiversity.species.habitat_description),
                     distribution_description=COALESCE(EXCLUDED.distribution_description, biodiversity.species.distribution_description),
                     updated_at=now()""",
                (resolved_key, common_name, scientific_name, description, habitat_description, distribution_description),
            )
            if image_data is not None:
                _ensure_media_binary_columns(cur)
                media_key = image_object_key or f"species/{resolved_key}/{uuid.uuid4().hex}.jpg"
                cur.execute(
                    "SELECT 1 FROM biodiversity.species_media WHERE species_key=%s AND object_key=%s",
                    (resolved_key, media_key),
                )
                if cur.fetchone() is None:
                    cur.execute(
                        """INSERT INTO biodiversity.species_media (species_key,object_key,alt_text,image_data,mime_type)
                           VALUES (%s,%s,%s,%s,%s)""",
                        (resolved_key, media_key, common_name, bytes(image_data), image_mime_type or "image/jpeg"),
                    )
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            """UPDATE biodiversity.species_proposals SET status=%s,reviewed_by=%s,review_notes=%s,
                      reviewed_at=now(),updated_at=now() WHERE id=%s RETURNING id,status,review_notes,reviewed_at""",
            (body.status, principal["id"], body.reviewNotes, proposal_id),
        )
        # Gán giá trị cho row.
        row = _record(cur, cur.fetchone())
    # Trả kết quả cho nơi gọi hàm.
    return row
