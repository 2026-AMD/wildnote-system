"""Science moderator/admin APIs for species and observation review."""
from __future__ import annotations

import re
import uuid
from datetime import datetime
from typing import Any, Literal

import psycopg
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from pydantic import BaseModel, ConfigDict, Field

from app.core.authentication import require_permissions, require_roles
from app.core.config import get_dsn
from app.core.storage import StorageError, delete_object, save_species_image

router = APIRouter(prefix="/admin", tags=["Admin - Biodiversity"])
client_router = APIRouter(tags=["Species proposals"])


def _camel(name: str) -> str:
    return re.sub(r"_([a-z])", lambda m: m.group(1).upper(), name)


def _record(cursor, row) -> dict[str, Any]:
    result = {_camel(col.name): value for col, value in zip(cursor.description, row)}
    for key, value in result.items():
        if isinstance(value, (datetime,)):
            result[key] = value.isoformat()
        elif isinstance(value, uuid.UUID):
            result[key] = str(value)
    return result


class ProposalRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    speciesKey: str | None = Field(default=None, alias="speciesKey", max_length=120)
    commonName: str = Field(alias="commonName", min_length=1, max_length=255)
    scientificName: str | None = Field(default=None, alias="scientificName", max_length=255)
    description: str | None = None
    habitatDescription: str | None = Field(default=None, alias="habitatDescription")
    distributionDescription: str | None = Field(default=None, alias="distributionDescription")


class ObservationReviewRequest(BaseModel):
    status: Literal["approved", "rejected", "pending"]
    reason: str | None = Field(default=None, max_length=2000)


class ProposalReviewRequest(BaseModel):
    status: Literal["approved", "rejected"]
    speciesKey: str | None = Field(default=None, alias="speciesKey", max_length=120)
    reviewNotes: str | None = Field(default=None, alias="reviewNotes", max_length=2000)


class SpeciesUpdateRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    commonName: str | None = Field(default=None, alias="commonName", max_length=255)
    scientificName: str | None = Field(default=None, alias="scientificName", max_length=255)
    localName: str | None = Field(default=None, alias="localName", max_length=255)
    colorDescription: str | None = Field(default=None, alias="colorDescription")
    colorHex: str | None = Field(default=None, alias="colorHex", pattern=r"^(#[0-9A-Fa-f]{6})?$")
    habitatDescription: str | None = Field(default=None, alias="habitatDescription")
    distributionDescription: str | None = Field(default=None, alias="distributionDescription")
    warningText: str | None = Field(default=None, alias="warningText")
    description: str | None = None
    conservationStatus: str | None = Field(default=None, alias="conservationStatus", max_length=30)


class SpeciesCreateRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    speciesKey: str = Field(alias="speciesKey", min_length=1, max_length=120, pattern=r"^[a-z0-9\-_]+$")
    commonName: str = Field(alias="commonName", min_length=1, max_length=255)
    scientificName: str | None = Field(default=None, alias="scientificName", max_length=255)
    localName: str | None = Field(default=None, alias="localName", max_length=255)
    colorDescription: str | None = Field(default=None, alias="colorDescription")
    colorHex: str | None = Field(default=None, alias="colorHex", pattern=r"^(#[0-9A-Fa-f]{6})?$")
    habitatDescription: str | None = Field(default=None, alias="habitatDescription")
    distributionDescription: str | None = Field(default=None, alias="distributionDescription")
    warningText: str | None = Field(default=None, alias="warningText")
    description: str | None = None
    conservationStatus: str | None = Field(default=None, alias="conservationStatus", max_length=30)


class SpeciesMediaRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    objectKey: str = Field(alias="objectKey", min_length=1, max_length=1000)
    altText: str | None = Field(default=None, alias="altText", max_length=500)
    photographer: str | None = Field(default=None, alias="photographer", max_length=255)
    licenseName: str | None = Field(default=None, alias="licenseName", max_length=100)


_MEDIA_COLUMNS = "id,object_key,alt_text,photographer,license_name,created_at"
_COLOR_MIGRATION_DETAIL = (
    "Species colors are not enabled in the database. Apply "
    "infrastructure/postgres/sql/08_species_color_hex.sql as the database owner."
)


def _has_color_hex_column(cur) -> bool:
    cur.execute(
        """SELECT EXISTS (
               SELECT 1 FROM information_schema.columns
               WHERE table_schema='biodiversity'
                 AND table_name='species'
                 AND column_name='color_hex'
           )"""
    )
    return cur.fetchone()[0]


def media_public_url(species_key: str, media_id: Any) -> str:
    """URL cong khai (relative den gateway) ma client/app/website dung de hinh.

    Relative vi gateway (port 8000) la diem vao duy nhat — host tu tinh ben client.
    """
    return f"/species/{species_key}/media/{media_id}"


def _media_record(cursor, species_key: str, row) -> dict[str, Any]:
    """Dong species_media kem imageUrl de admin ngay xem duoc anh."""
    item = _record(cursor, row)
    item["imageUrl"] = media_public_url(species_key, item.get("id"))
    return item


@router.get("/dashboard")
def dashboard(_: dict[str, Any] = Depends(require_permissions(
    "biodiversity.observations.review",
    "biodiversity.species.create",
    "biodiversity.species.update",
    "biodiversity.media.manage",
))):
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM biodiversity.species")
        species = cur.fetchone()[0]
        cur.execute("SELECT count(*) FROM biodiversity.observations")
        observations_total = cur.fetchone()[0]
        cur.execute("SELECT count(*) FROM biodiversity.observations WHERE status = 'pending'")
        pending_observations = cur.fetchone()[0]
        cur.execute("SELECT count(*) FROM biodiversity.species_proposals WHERE status = 'pending'")
        pending_proposals = cur.fetchone()[0]
    return {"speciesCount": species, "observationTotal": observations_total, "pendingObservations": pending_observations, "pendingSpeciesProposals": pending_proposals}


@router.get("/observations")
def list_observations(
    review_status: str = Query(default="pending", alias="status", pattern="^(pending|approved|rejected)$"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: dict[str, Any] = Depends(require_permissions("biodiversity.observations.review")),
):
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT o.id,o.user_id,o.species_key,s.common_name,s.scientific_name,
                      o.latitude,o.longitude,o.scan_id,sc.match_score,
                      o.observed_at,o.notes,o.visibility,o.status,o.created_at
               FROM biodiversity.observations o
               LEFT JOIN biodiversity.species s ON s.species_key=o.species_key
               LEFT JOIN ai_vision.scans sc ON sc.id=o.scan_id
               WHERE o.status=%s ORDER BY o.created_at DESC LIMIT %s OFFSET %s""",
            (review_status, limit, offset),
        )
        items = [_record(cur, row) for row in cur.fetchall()]
        cur.execute("SELECT count(*) FROM biodiversity.observations WHERE status=%s", (review_status,))
        total = cur.fetchone()[0]
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.patch("/observations/{observation_id}/review")
def review_observation(
    observation_id: uuid.UUID,
    body: ObservationReviewRequest,
    principal: dict[str, Any] = Depends(require_permissions("biodiversity.observations.review")),
):
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        cur.execute(
            "UPDATE biodiversity.observations SET status=%s, updated_at=now() WHERE id=%s RETURNING id,status",
            (body.status, observation_id),
        )
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Observation not found")
        cur.execute(
            "INSERT INTO biodiversity.moderation_actions (observation_id,moderator_user_id,action,reason) VALUES (%s,%s,%s,%s)",
            (observation_id, uuid.UUID(principal["id"]), body.status, body.reason),
        )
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
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        filters = []
        params: list[Any] = []
        if q:
            filters.append("(s.common_name ILIKE %s OR s.scientific_name ILIKE %s OR s.species_key ILIKE %s)")
            search = f"%{q.strip()}%"
            params.extend((search, search, search))
        if threatened:
            filters.append("s.conservation_status IN ('VU', 'EN', 'CR')")
        if missingImages:
            filters.append("NOT EXISTS (SELECT 1 FROM biodiversity.species_media m WHERE m.species_key=s.species_key)")
        where = " WHERE " + " AND ".join(filters) if filters else ""
        cur.execute(
            select + where + " ORDER BY s.common_name LIMIT %s OFFSET %s",
            (*params, limit, offset),
        )
        items = []
        for row in cur.fetchall():
            item = _record(cur, row)
            cover_id = item.pop("coverMediaId", None)
            item["imageUrl"] = media_public_url(item["speciesKey"], cover_id) if cover_id else None
            items.append(item)
        count_filters = []
        count_params: list[Any] = []
        if q:
            count_filters.append("(common_name ILIKE %s OR scientific_name ILIKE %s OR species_key ILIKE %s)")
            search = f"%{q.strip()}%"
            count_params.extend((search, search, search))
        if threatened:
            count_filters.append("conservation_status IN ('VU', 'EN', 'CR')")
        if missingImages:
            count_filters.append("NOT EXISTS (SELECT 1 FROM biodiversity.species_media m WHERE m.species_key=species.species_key)")
        count_where = " WHERE " + " AND ".join(count_filters) if count_filters else ""
        cur.execute("SELECT count(*) FROM biodiversity.species" + count_where, count_params)
        total = cur.fetchone()[0]
    return {"items": items, "count": len(items), "total": total, "limit": limit, "offset": offset}


@router.put("/species/{species_key}")
def update_species(
    species_key: str,
    body: SpeciesUpdateRequest,
    _: dict[str, Any] = Depends(require_permissions("biodiversity.species.update")),
):
    columns = {
        "commonName": "common_name", "scientificName": "scientific_name", "localName": "local_name",
        "colorDescription": "color_description", "colorHex": "color_hex", "habitatDescription": "habitat_description",
        "distributionDescription": "distribution_description", "warningText": "warning_text",
        "description": "description", "conservationStatus": "conservation_status",
    }
    values = {columns[key]: value for key, value in body.model_dump(exclude_unset=True, by_alias=True).items()}
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        if "color_hex" in values and not _has_color_hex_column(cur):
            if values["color_hex"] is not None:
                raise HTTPException(status_code=503, detail=_COLOR_MIGRATION_DETAIL)
            values.pop("color_hex")
        if not values:
            raise HTTPException(status_code=422, detail="At least one field is required")
        assignments = ", ".join(f"{column}=%({column})s" for column in values)
        values["species_key"] = species_key
        cur.execute(
            f"UPDATE biodiversity.species SET {assignments}, updated_at=now() WHERE species_key=%(species_key)s RETURNING species_key,common_name,scientific_name,local_name,color_description,habitat_description,distribution_description,warning_text,description,conservation_status",
            values,
        )
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Species not found")
        return _record(cur, row)


@router.post("/species", status_code=status.HTTP_201_CREATED)
def create_species(
    body: SpeciesCreateRequest,
    _: dict[str, Any] = Depends(require_permissions("biodiversity.species.create")),
):
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        has_color_column = _has_color_hex_column(cur)
        if body.colorHex is not None and not has_color_column:
            raise HTTPException(status_code=503, detail=_COLOR_MIGRATION_DETAIL)
        if not has_color_column:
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
            return _record(cur, cur.fetchone())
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
        row = cur.fetchone()
        return _record(cur, row)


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
        "biodiversity.media.manage",
    )),
):
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        cur.execute(f"SELECT {_SPECIES_COLUMNS} FROM biodiversity.species AS s WHERE s.species_key=%s", (species_key,))
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Species not found")
        species = _record(cur, row)
        cur.execute(
            """SELECT id,object_key,alt_text,photographer,license_name,created_at
               FROM biodiversity.species_media WHERE species_key=%s ORDER BY created_at DESC""",
            (species_key,),
        )
        species["media"] = [_media_record(cur, species_key, media_row) for media_row in cur.fetchall()]
        # imageUrl = anh dai dien (moi nhat) de admin + client dung chung
        species["imageUrl"] = species["media"][0]["imageUrl"] if species["media"] else None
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
    """Upload file anh tham chieu cho 1 loai (admin web chon file, khong can nhap tay object key)."""
    data = await file.read()
    try:
        object_key = save_species_image(species_key, data)
    except StorageError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    media = None
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        cur.execute("SELECT species_key FROM biodiversity.species WHERE species_key=%s", (species_key,))
        if cur.fetchone() is None:
            delete_object(object_key)  # khong de file moi khi loai khong ton tai
            raise HTTPException(status_code=404, detail="Species not found")
        try:
            cur.execute(
                """INSERT INTO biodiversity.species_media (species_key,object_key,alt_text,photographer,license_name)
                   VALUES (%s,%s,%s,%s,%s)
                   RETURNING id,object_key,alt_text,photographer,license_name,created_at""",
                (species_key, object_key, altText, photographer, licenseName),
            )
            row = cur.fetchone()
            media = _media_record(cur, species_key, row)
        except psycopg.Error:
            delete_object(object_key)  # rollback DB thi file cung khong o lai
            raise
    return media


@router.post("/species/{species_key}/media", status_code=status.HTTP_201_CREATED)
def add_species_media(
    species_key: str,
    body: SpeciesMediaRequest,
    _: dict[str, Any] = Depends(require_permissions("biodiversity.media.manage")),
):
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        cur.execute("SELECT species_key FROM biodiversity.species WHERE species_key=%s", (species_key,))
        if cur.fetchone() is None:
            raise HTTPException(status_code=404, detail="Species not found")
        cur.execute(
            """INSERT INTO biodiversity.species_media (species_key,object_key,alt_text,photographer,license_name)
               VALUES (%s,%s,%s,%s,%s)
               RETURNING id,object_key,alt_text,photographer,license_name,created_at""",
            (species_key, body.objectKey.strip(), body.altText, body.photographer, body.licenseName),
        )
        row = cur.fetchone()
        return _media_record(cur, species_key, row)


@router.delete("/species/{species_key}/media/{media_id}")
def delete_species_media(
    species_key: str,
    media_id: uuid.UUID,
    _: dict[str, Any] = Depends(require_permissions("biodiversity.media.manage")),
):
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        cur.execute(
            "DELETE FROM biodiversity.species_media WHERE id=%s AND species_key=%s RETURNING id,object_key",
            (media_id, species_key),
        )
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Media not found")
    delete_object(row[1])  # xoa luon file tren dia khi bo media
    return {"deleted": True, "id": str(row[0])}


@router.get("/observations/{observation_id}")
def observation_detail(
    observation_id: uuid.UUID,
    _: dict[str, Any] = Depends(require_permissions("biodiversity.observations.review")),
):
    """Inspection view: photo media + GPS + AI Vision cosine similarity results."""
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT o.id,o.user_id,o.species_key,s.common_name,s.scientific_name,
                      o.latitude,o.longitude,o.observed_at,o.notes,o.visibility,o.status,
                      o.scan_id,o.created_at
               FROM biodiversity.observations o
               LEFT JOIN biodiversity.species s ON s.species_key=o.species_key
               WHERE o.id=%s""",
            (observation_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Observation not found")
        observation = _record(cur, row)

        cur.execute(
            """SELECT id,object_key,caption,created_at
               FROM biodiversity.observation_media WHERE observation_id=%s ORDER BY created_at""",
            (observation_id,),
        )
        observation["media"] = [_record(cur, media_row) for media_row in cur.fetchall()]

        scan_id = observation.get("scanId")
        observation["scan"] = None
        observation["predictions"] = []
        if scan_id:
            cur.execute(
                """SELECT id,image_object_key,status,model_version,selected_species_key,
                          match_score,created_at,completed_at
                   FROM ai_vision.scans WHERE id=%s""",
                (scan_id,),
            )
            scan_row = cur.fetchone()
            if scan_row is not None:
                observation["scan"] = _record(cur, scan_row)
                cur.execute(
                    """SELECT species_key,similarity_score,model_version,created_at
                       FROM ai_vision.scan_predictions WHERE scan_id=%s
                       ORDER BY similarity_score DESC LIMIT 10""",
                    (scan_id,),
                )
                observation["predictions"] = [_record(cur, pred_row) for pred_row in cur.fetchall()]
    return observation


@router.delete("/species/{species_key}")
def delete_species(
    species_key: str,
    _: dict[str, Any] = Depends(require_permissions("biodiversity.species.update")),
):
    """Remove a catalogue record (client content configuration).

    Blocked with409 while field observations still reference the species;
    reference images are removed together with the record.
    """
    object_keys: list[str] = []
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        cur.execute("SELECT species_key FROM biodiversity.species WHERE species_key=%s", (species_key,))
        if cur.fetchone() is None:
            raise HTTPException(status_code=404, detail="Species not found")
        cur.execute("SELECT count(*) FROM biodiversity.observations WHERE species_key=%s", (species_key,))
        observations = cur.fetchone()[0]
        if observations:
            raise HTTPException(
                status_code=409,
                detail=f"Cannot delete: {observations} field observation(s) still reference this species.",
            )
        cur.execute(
            "SELECT object_key FROM biodiversity.species_media WHERE species_key=%s",
            (species_key,),
        )
        object_keys = [row[0] for row in cur.fetchall()]
        cur.execute("DELETE FROM biodiversity.species_media WHERE species_key=%s", (species_key,))
        cur.execute(
            "DELETE FROM biodiversity.species WHERE species_key=%s RETURNING species_key",
            (species_key,),
        )
        row = cur.fetchone()
    for object_key in object_keys:
        delete_object(object_key)
    return {"deleted": True, "speciesKey": row[0]}


@client_router.post("/species-proposals", status_code=status.HTTP_201_CREATED)
def submit_species_proposal(
    body: ProposalRequest,
    principal: dict[str, Any] = Depends(require_roles("customer")),
):
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        cur.execute(
            """INSERT INTO biodiversity.species_proposals
               (proposed_by,suggested_species_key,common_name,scientific_name,description,habitat_description,distribution_description)
               VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id,status,created_at""",
            (principal["id"], body.speciesKey, body.commonName.strip(), body.scientificName,
             body.description, body.habitatDescription, body.distributionDescription),
        )
        return _record(cur, cur.fetchone())


@router.get("/species-proposals")
def list_species_proposals(
    proposal_status: str = Query(default="pending", alias="status", pattern="^(pending|approved|rejected)$"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: dict[str, Any] = Depends(require_permissions("biodiversity.species.approve")),
):
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT id,proposed_by,suggested_species_key,common_name,scientific_name,description,
                      habitat_description,distribution_description,status,review_notes,created_at
               FROM biodiversity.species_proposals WHERE status=%s ORDER BY created_at DESC LIMIT %s OFFSET %s""",
            (proposal_status, limit, offset),
        )
        items = [_record(cur, row) for row in cur.fetchall()]
        cur.execute("SELECT count(*) FROM biodiversity.species_proposals WHERE status=%s", (proposal_status,))
        total = cur.fetchone()[0]
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.patch("/species-proposals/{proposal_id}/review")
def review_species_proposal(
    proposal_id: uuid.UUID,
    body: ProposalReviewRequest,
    principal: dict[str, Any] = Depends(require_permissions("biodiversity.species.approve")),
):
    if body.status == "approved" and not body.speciesKey:
        raise HTTPException(status_code=422, detail="speciesKey is required when approving a proposal")
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT common_name,scientific_name,description,habitat_description,distribution_description
               FROM biodiversity.species_proposals WHERE id=%s FOR UPDATE""",
            (proposal_id,),
        )
        proposal = cur.fetchone()
        if proposal is None:
            raise HTTPException(status_code=404, detail="Species proposal not found")
        if body.status == "approved":
            cur.execute(
                """INSERT INTO biodiversity.species
                   (species_key,common_name,scientific_name,description,habitat_description,distribution_description)
                   VALUES (%s,%s,%s,%s,%s,%s)
                   ON CONFLICT (species_key) DO UPDATE SET common_name=EXCLUDED.common_name,
                     scientific_name=EXCLUDED.scientific_name,description=EXCLUDED.description,
                     habitat_description=EXCLUDED.habitat_description,
                     distribution_description=EXCLUDED.distribution_description,updated_at=now()""",
                (body.speciesKey, *proposal),
            )
        cur.execute(
            """UPDATE biodiversity.species_proposals SET status=%s,reviewed_by=%s,review_notes=%s,
                      reviewed_at=now(),updated_at=now() WHERE id=%s RETURNING id,status,review_notes,reviewed_at""",
            (body.status, principal["id"], body.reviewNotes, proposal_id),
        )
        row = _record(cur, cur.fetchone())
    return row
