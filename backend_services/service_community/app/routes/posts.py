"""Authenticated post, comment and abuse-report API."""
from __future__ import annotations
import base64
import binascii
import re
import uuid
from pathlib import Path
from typing import Any, Literal
import psycopg
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from app.core.authentication import current_principal
from app.core.config import get_dsn
from app.db.models_social import row_to_dict as _record

router = APIRouter(tags=["Community - Posts"])
POST_MEDIA_DIR = Path(__file__).resolve().parents[2] / "uploads" / "posts"
MAX_POST_IMAGE_BYTES = 10 * 1024 * 1024


def _detect_image_ext(data: bytes) -> str | None:
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return ".gif"
    return None


def _decode_base64_image(raw: str) -> bytes:
    cleaned = raw.strip()
    if "," in cleaned and cleaned.lower().startswith("data:"):
        cleaned = cleaned.split(",", 1)[1]
    try:
        return base64.b64decode(cleaned, validate=False)
    except (binascii.Error, ValueError) as exc:
        raise HTTPException(status_code=415, detail="Invalid base64 image data") from exc


def _store_post_image_bytes(contents: bytes) -> str:
    if not contents:
        raise HTTPException(status_code=415, detail="Uploaded image is empty")
    if len(contents) > MAX_POST_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image must be 10 MB or smaller")
    extension = _detect_image_ext(contents)
    if extension is None:
        raise HTTPException(
            status_code=415,
            detail="Only JPEG, PNG, WebP or GIF images are supported",
        )
    filename = f"{uuid.uuid4().hex}{extension}"
    POST_MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    destination = POST_MEDIA_DIR / filename
    destination.write_bytes(contents)
    return filename


class CreatePost(BaseModel):
    body: str = Field(min_length=1, max_length=10000)
    visibility: Literal["public", "private", "followers"] = "public"
    imageBase64: str | None = None


class PostImageBase64Body(BaseModel):
    imageBase64: str = Field(min_length=8)


class CreateComment(BaseModel):
    body: str = Field(min_length=1, max_length=5000)
    parentCommentId: uuid.UUID | None = None


class CreateReport(BaseModel):
    subjectType: Literal["post", "comment"]
    subjectId: uuid.UUID
    reasonCode: str = Field(min_length=2, max_length=60)
    details: str | None = Field(default=None, max_length=2000)


@router.get("/posts/media/{filename}")
def get_post_image(filename: str):
    if not re.fullmatch(r"[a-f0-9]{32}\.(?:jpg|png|webp|gif)", filename):
        raise HTTPException(status_code=404, detail="Image not found")
    path = POST_MEDIA_DIR / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Image not found")
    return FileResponse(path)


@router.get("/posts")
def list_posts(limit: int = Query(default=30, ge=1, le=100), offset: int = Query(default=0, ge=0)):
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        cur.execute("""SELECT p.id,p.author_user_id,p.body,p.visibility,p.status,p.created_at,p.updated_at,
                   u.display_name AS author_display_name,
                   (SELECT '/posts/media/' || pm.object_key FROM community.post_media pm
                    WHERE pm.post_id=p.id AND pm.media_type='image' ORDER BY pm.sort_order, pm.created_at DESC LIMIT 1) AS image_url,
                   (SELECT count(*) FROM community.comments c WHERE c.post_id=p.id AND c.status='active') comment_count,
                   (SELECT count(*) FROM community.post_reactions r WHERE r.post_id=p.id) reaction_count
                   FROM community.posts p
                   LEFT JOIN auth.users u ON u.id=p.author_user_id::text
                   WHERE p.status IN ('active', 'pending') AND p.visibility='public'
                   ORDER BY p.created_at DESC LIMIT %s OFFSET %s""", (limit, offset))
        items = [_record(cur, row) for row in cur.fetchall()]
    return {"items": items, "count": len(items), "limit": limit, "offset": offset}


@router.post("/posts", status_code=status.HTTP_201_CREATED)
def create_post(body: CreatePost, principal: dict[str, Any] = Depends(current_principal)):
    text = body.body.strip()
    if not text:
        raise HTTPException(status_code=422, detail="Post body cannot be empty")
    saved_filename: str | None = None
    if body.imageBase64:
        saved_filename = _store_post_image_bytes(_decode_base64_image(body.imageBase64))
    try:
        with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO community.posts(author_user_id,body,visibility,status) VALUES(%s,%s,%s,'pending') RETURNING id,author_user_id,body,visibility,status,created_at",
                (uuid.UUID(principal["id"]), text, body.visibility),
            )
            post = _record(cur, cur.fetchone())
            if saved_filename:
                cur.execute(
                    """INSERT INTO community.post_media(post_id,object_key,media_type)
                       VALUES(%s,%s,'image')""",
                    (uuid.UUID(post["id"]), saved_filename),
                )
                post["imageUrl"] = f"/posts/media/{saved_filename}"
            return post
    except Exception:
        if saved_filename:
            (POST_MEDIA_DIR / saved_filename).unlink(missing_ok=True)
        raise


def _attach_media_to_post(post_id: uuid.UUID, author_id: str, filename: str) -> dict[str, Any]:
    destination = POST_MEDIA_DIR / filename
    try:
        with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
            cur.execute(
                """SELECT id FROM community.posts
                   WHERE id=%s AND author_user_id=%s AND status IN ('pending', 'active')""",
                (post_id, uuid.UUID(author_id)),
            )
            if cur.fetchone() is None:
                raise HTTPException(status_code=404, detail="Post not found")
            cur.execute(
                """INSERT INTO community.post_media(post_id,object_key,media_type)
                   VALUES(%s,%s,'image') RETURNING id,post_id,object_key,media_type,created_at""",
                (post_id, filename),
            )
            media = _record(cur, cur.fetchone())
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    return {**media, "imageUrl": f"/posts/media/{filename}"}


@router.post("/posts/{post_id}/media", status_code=status.HTTP_201_CREATED)
async def upload_post_image(
    post_id: uuid.UUID,
    file: UploadFile = File(...),
    principal: dict[str, Any] = Depends(current_principal),
):
    contents = await file.read(MAX_POST_IMAGE_BYTES + 1)
    filename = _store_post_image_bytes(contents)
    return _attach_media_to_post(post_id, principal["id"], filename)


@router.post("/posts/{post_id}/media/base64", status_code=status.HTTP_201_CREATED)
def upload_post_image_base64(
    post_id: uuid.UUID,
    body: PostImageBase64Body,
    principal: dict[str, Any] = Depends(current_principal),
):
    contents = _decode_base64_image(body.imageBase64)
    filename = _store_post_image_bytes(contents)
    return _attach_media_to_post(post_id, principal["id"], filename)


@router.get("/posts/{post_id}/comments")
def list_comments(post_id: uuid.UUID, limit: int = Query(default=50, ge=1, le=200), offset: int = Query(default=0, ge=0)):
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        cur.execute("SELECT id FROM community.posts WHERE id=%s AND status IN ('active', 'pending')", (post_id,))
        if cur.fetchone() is None:
            raise HTTPException(status_code=404, detail="Post not found")
        cur.execute("SELECT id,post_id,author_user_id,parent_comment_id,body,status,created_at FROM community.comments WHERE post_id=%s AND status='active' ORDER BY created_at LIMIT %s OFFSET %s", (post_id, limit, offset))
        rows = [_record(cur, row) for row in cur.fetchall()]
    return {"items": rows, "count": len(rows)}


@router.post("/posts/{post_id}/comments", status_code=status.HTTP_201_CREATED)
def create_comment(post_id: uuid.UUID, body: CreateComment, principal: dict[str, Any] = Depends(current_principal)):
    content = body.body.strip()
    if not content:
        raise HTTPException(status_code=422, detail="Comment cannot be empty")
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        cur.execute("SELECT id FROM community.posts WHERE id=%s AND status IN ('active', 'pending')", (post_id,))
        if cur.fetchone() is None:
            raise HTTPException(status_code=404, detail="Post not found")
        if body.parentCommentId:
            cur.execute("SELECT id FROM community.comments WHERE id=%s AND post_id=%s AND status='active'", (body.parentCommentId, post_id))
            if cur.fetchone() is None:
                raise HTTPException(status_code=404, detail="Parent comment not found")
        cur.execute("INSERT INTO community.comments(post_id,author_user_id,parent_comment_id,body) VALUES(%s,%s,%s,%s) RETURNING id,post_id,author_user_id,parent_comment_id,body,status,created_at", (post_id, uuid.UUID(principal["id"]), body.parentCommentId, content))
        return _record(cur, cur.fetchone())


@router.post("/reports", status_code=status.HTTP_201_CREATED)
def create_report(body: CreateReport, principal: dict[str, Any] = Depends(current_principal)):
    table = "community.posts" if body.subjectType == "post" else "community.comments"
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id FROM {table} WHERE id=%s", (body.subjectId,))
        if cur.fetchone() is None:
            raise HTTPException(status_code=404, detail="Reported content not found")
        cur.execute("INSERT INTO community.content_reports(reporter_user_id,subject_type,subject_id,reason_code,details) VALUES(%s,%s,%s,%s,%s) RETURNING id,status,created_at", (principal["id"], body.subjectType, body.subjectId, body.reasonCode.strip(), body.details))
        return _record(cur, cur.fetchone())
