"""Authenticated post, comment and abuse-report API."""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations
# Nạp thành phần cần dùng: base64.
import base64
# Nạp thành phần cần dùng: binascii.
import binascii
# Nạp thành phần cần dùng: re.
import re
# Nạp thành phần cần dùng: uuid.
import uuid
# Nạp thành phần cần dùng: Any, Literal.
from typing import Any, Literal
# Nạp thành phần cần dùng: psycopg.
import psycopg
# Nạp thành phần cần dùng: APIRouter, Depends, File.
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
# Nạp thành phần cần dùng: Response.
from fastapi.responses import Response
# Nạp thành phần cần dùng: BaseModel, Field.
from pydantic import BaseModel, Field
# Nạp thành phần cần dùng: current_principal.
from app.core.authentication import current_principal
# Nạp thành phần cần dùng: get_dsn.
from app.core.config import get_dsn
# Nạp thành phần cần dùng: row_to_dict.
from app.db.models_social import row_to_dict as _record

# Gán giá trị cho router.
router = APIRouter(tags=["Community - Posts"])
# Gán giá trị cho MAX_POST_IMAGE_BYTES.
MAX_POST_IMAGE_BYTES = 10 * 1024 * 1024
# Mapping phan mo rong sang MIME type de luu vao PostgreSQL.
_EXT_TO_MIME = {
    ".jpg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".gif": "image/gif",
}


# Định nghĩa hàm _detect_image_ext và các bước xử lý của hàm.
def _detect_image_ext(data: bytes) -> str | None:
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if data.startswith(b"\xff\xd8\xff"):
        # Trả kết quả cho nơi gọi hàm.
        return ".jpg"
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        # Trả kết quả cho nơi gọi hàm.
        return ".png"
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        # Trả kết quả cho nơi gọi hàm.
        return ".webp"
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if data.startswith((b"GIF87a", b"GIF89a")):
        # Trả kết quả cho nơi gọi hàm.
        return ".gif"
    # Trả kết quả cho nơi gọi hàm.
    return None


# Định nghĩa hàm _decode_base64_image và các bước xử lý của hàm.
def _decode_base64_image(raw: str) -> bytes:
    # Gán giá trị cho cleaned.
    cleaned = raw.strip()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if "," in cleaned and cleaned.lower().startswith("data:"):
        # Gán giá trị cho cleaned.
        cleaned = cleaned.split(",", 1)[1]
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Trả kết quả cho nơi gọi hàm.
        return base64.b64decode(cleaned, validate=False)
    except (binascii.Error, ValueError) as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=415, detail="Invalid base64 image data") from exc


# Định nghĩa hàm _ensure_post_media_columns và các bước xử lý của hàm.
def _ensure_post_media_columns(cur) -> None:
    """Dam bao bang community.post_media da co cot image_data va mime_type."""
    cur.execute(
        """SELECT count(*) FROM information_schema.columns
           WHERE table_schema='community'
             AND table_name='post_media'
             AND column_name IN ('image_data', 'mime_type')"""
    )
    if cur.fetchone()[0] >= 2:
        return
    try:
        cur.execute("SAVEPOINT sp_post_media_cols")
        cur.execute(
            """ALTER TABLE community.post_media
               ADD COLUMN IF NOT EXISTS image_data BYTEA,
               ADD COLUMN IF NOT EXISTS mime_type VARCHAR(64)"""
        )
        cur.execute("RELEASE SAVEPOINT sp_post_media_cols")
    except psycopg.Error:
        cur.execute("ROLLBACK TO SAVEPOINT sp_post_media_cols")


# Định nghĩa hàm _prepare_post_image và các bước xử lý của hàm.
def _prepare_post_image(contents: bytes) -> tuple[str, str]:
    """Kiem tra dinh dang & kich thuoc anh, tra ve (object_key, mime_type) khong ghi ra disk."""
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not contents:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=415, detail="Uploaded image is empty")
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if len(contents) > MAX_POST_IMAGE_BYTES:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=413, detail="Image must be 10 MB or smaller")
    # Gán giá trị cho extension.
    extension = _detect_image_ext(contents)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if extension is None:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(
            status_code=415,
            detail="Only JPEG, PNG, WebP or GIF images are supported",
        )
    # Trả kết quả cho nơi gọi hàm.
    return f"{uuid.uuid4().hex}{extension}", _EXT_TO_MIME[extension]


# Định nghĩa lớp CreatePost để nhóm dữ liệu và hành vi liên quan.
class CreatePost(BaseModel):
    # Gán giá trị cho body.
    body: str = Field(min_length=1, max_length=10000)
    # Gán giá trị cho visibility.
    visibility: Literal["public", "private", "followers"] = "public"
    # Gán giá trị cho imageBase64.
    imageBase64: str | None = None


# Định nghĩa lớp PostImageBase64Body để nhóm dữ liệu và hành vi liên quan.
class PostImageBase64Body(BaseModel):
    # Gán giá trị cho imageBase64.
    imageBase64: str = Field(min_length=8)


# Định nghĩa lớp CreateComment để nhóm dữ liệu và hành vi liên quan.
class CreateComment(BaseModel):
    # Gán giá trị cho body.
    body: str = Field(min_length=1, max_length=5000)
    # Gán giá trị cho parentCommentId.
    parentCommentId: uuid.UUID | None = None


# Định nghĩa lớp CreateReport để nhóm dữ liệu và hành vi liên quan.
class CreateReport(BaseModel):
    # Gán giá trị cho subjectType.
    subjectType: Literal["post", "comment"]
    # Gán giá trị cho subjectId.
    subjectId: uuid.UUID
    # Gán giá trị cho reasonCode.
    reasonCode: str = Field(min_length=2, max_length=60)
    # Gán giá trị cho details.
    details: str | None = Field(default=None, max_length=2000)


@router.get("/posts/media/{filename}")
def get_post_image(filename: str):
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not re.fullmatch(r"[a-f0-9]{32}\.(?:jpg|png|webp|gif)", filename):
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=404, detail="Image not found")
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT image_data, mime_type
               FROM community.post_media
               WHERE object_key=%s AND image_data IS NOT NULL
               ORDER BY created_at DESC LIMIT 1""",
            (filename,),
        )
        row = cur.fetchone()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if row is None or row[0] is None:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=404, detail="Image not found")
    # Trả kết quả cho nơi gọi hàm.
    return Response(
        content=bytes(row[0]),
        media_type=row[1] or "image/jpeg",
        headers={"Cache-Control": "public, max-age=86400"},
    )


@router.get("/posts")
def list_posts(limit: int = Query(default=30, ge=1, le=100), offset: int = Query(default=0, ge=0)):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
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
        # Gán giá trị cho items.
        items = [_record(cur, row) for row in cur.fetchall()]
    # Trả kết quả cho nơi gọi hàm.
    return {"items": items, "count": len(items), "limit": limit, "offset": offset}


@router.post("/posts", status_code=status.HTTP_201_CREATED)
def create_post(body: CreatePost, principal: dict[str, Any] = Depends(current_principal)):
    # Gán giá trị cho text.
    text = body.body.strip()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not text:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=422, detail="Post body cannot be empty")
    # Gán giá trị cho saved_filename, image_bytes, image_mime.
    saved_filename: str | None = None
    image_bytes: bytes | None = None
    image_mime: str | None = None
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if body.imageBase64:
        # Gán giá trị cho image_bytes.
        image_bytes = _decode_base64_image(body.imageBase64)
        # Gán giá trị cho saved_filename, image_mime.
        saved_filename, image_mime = _prepare_post_image(image_bytes)
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            "INSERT INTO community.posts(author_user_id,body,visibility,status) VALUES(%s,%s,%s,'pending') RETURNING id,author_user_id,body,visibility,status,created_at",
            (uuid.UUID(principal["id"]), text, body.visibility),
        )
        # Gán giá trị cho post.
        post = _record(cur, cur.fetchone())
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if saved_filename and image_bytes is not None:
            _ensure_post_media_columns(cur)
            # Gọi cur.execute để thực hiện bước xử lý.
            cur.execute(
                """INSERT INTO community.post_media(post_id,object_key,media_type,image_data,mime_type)
                   VALUES(%s,%s,'image',%s,%s)""",
                (uuid.UUID(post["id"]), saved_filename, image_bytes, image_mime),
            )
            # Gán giá trị cho post['imageUrl'].
            post["imageUrl"] = f"/posts/media/{saved_filename}"
        # Trả kết quả cho nơi gọi hàm.
        return post


# Định nghĩa hàm _attach_media_to_post và các bước xử lý của hàm.
def _attach_media_to_post(
    post_id: uuid.UUID,
    author_id: str,
    filename: str,
    contents: bytes,
    mime_type: str,
) -> dict[str, Any]:
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            """SELECT id FROM community.posts
               WHERE id=%s AND author_user_id=%s AND status IN ('pending', 'active')""",
            (post_id, uuid.UUID(author_id)),
        )
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if cur.fetchone() is None:
            # Báo lỗi để nơi gọi xử lý.
            raise HTTPException(status_code=404, detail="Post not found")
        _ensure_post_media_columns(cur)
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            """INSERT INTO community.post_media(post_id,object_key,media_type,image_data,mime_type)
               VALUES(%s,%s,'image',%s,%s) RETURNING id,post_id,object_key,media_type,created_at""",
            (post_id, filename, contents, mime_type),
        )
        # Gán giá trị cho media.
        media = _record(cur, cur.fetchone())
    # Trả kết quả cho nơi gọi hàm.
    return {**media, "imageUrl": f"/posts/media/{filename}"}


@router.post("/posts/{post_id}/media", status_code=status.HTTP_201_CREATED)
async def upload_post_image(
    post_id: uuid.UUID,
    file: UploadFile = File(...),
    principal: dict[str, Any] = Depends(current_principal),
):
    # Gán giá trị cho contents.
    contents = await file.read(MAX_POST_IMAGE_BYTES + 1)
    # Gán giá trị cho filename, mime_type.
    filename, mime_type = _prepare_post_image(contents)
    # Trả kết quả cho nơi gọi hàm.
    return _attach_media_to_post(post_id, principal["id"], filename, contents, mime_type)


@router.post("/posts/{post_id}/media/base64", status_code=status.HTTP_201_CREATED)
def upload_post_image_base64(
    post_id: uuid.UUID,
    body: PostImageBase64Body,
    principal: dict[str, Any] = Depends(current_principal),
):
    # Gán giá trị cho contents.
    contents = _decode_base64_image(body.imageBase64)
    # Gán giá trị cho filename, mime_type.
    filename, mime_type = _prepare_post_image(contents)
    # Trả kết quả cho nơi gọi hàm.
    return _attach_media_to_post(post_id, principal["id"], filename, contents, mime_type)


@router.get("/posts/moderation-notifications/mine")
def list_my_moderation_notifications(principal: dict[str, Any] = Depends(current_principal)):
    uid = uuid.UUID(principal["id"])
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT c.id, 'comment' AS subject_type, c.post_id, c.body, c.status,
                      c.moderation_reason, COALESCE(c.moderated_at, c.created_at) AS moderated_at
               FROM community.comments c
               WHERE c.author_user_id=%s AND c.status='hidden'
               UNION ALL
               SELECT p.id, 'post' AS subject_type, p.id AS post_id, p.body, p.status,
                      p.moderation_reason, COALESCE(p.moderated_at, p.created_at) AS moderated_at
               FROM community.posts p
               WHERE p.author_user_id=%s AND p.status='hidden'
               ORDER BY moderated_at DESC LIMIT 30""",
            (uid, uid),
        )
        rows = [_record(cur, row) for row in cur.fetchall()]
    return {"items": rows, "count": len(rows)}


@router.get("/posts/{post_id}/comments")
def list_comments(post_id: uuid.UUID, limit: int = Query(default=50, ge=1, le=200), offset: int = Query(default=0, ge=0)):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("SELECT id FROM community.posts WHERE id=%s AND status IN ('active', 'pending')", (post_id,))
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if cur.fetchone() is None:
            # Báo lỗi để nơi gọi xử lý.
            raise HTTPException(status_code=404, detail="Post not found")
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            """SELECT c.id,c.post_id,c.author_user_id,c.parent_comment_id,c.body,c.status,
                      c.moderation_reason,c.moderated_at,c.created_at,
                      u.display_name AS author_display_name
               FROM community.comments c
               LEFT JOIN auth.users u ON u.id=c.author_user_id::text
               WHERE c.post_id=%s AND c.status IN ('active', 'hidden')
               ORDER BY c.created_at LIMIT %s OFFSET %s""",
            (post_id, limit, offset),
        )
        # Gán giá trị cho rows.
        rows = [_record(cur, row) for row in cur.fetchall()]
    # Trả kết quả cho nơi gọi hàm.
    return {"items": rows, "count": len(rows)}


@router.post("/posts/{post_id}/comments", status_code=status.HTTP_201_CREATED)
def create_comment(post_id: uuid.UUID, body: CreateComment, principal: dict[str, Any] = Depends(current_principal)):
    # Gán giá trị cho content.
    content = body.body.strip()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not content:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=422, detail="Comment cannot be empty")
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("SELECT id FROM community.posts WHERE id=%s AND status IN ('active', 'pending')", (post_id,))
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if cur.fetchone() is None:
            # Báo lỗi để nơi gọi xử lý.
            raise HTTPException(status_code=404, detail="Post not found")
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if body.parentCommentId:
            # Gọi cur.execute để thực hiện bước xử lý.
            cur.execute("SELECT id FROM community.comments WHERE id=%s AND post_id=%s AND status='active'", (body.parentCommentId, post_id))
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if cur.fetchone() is None:
                # Báo lỗi để nơi gọi xử lý.
                raise HTTPException(status_code=404, detail="Parent comment not found")
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            """INSERT INTO community.comments(post_id,author_user_id,parent_comment_id,body)
               VALUES(%s,%s,%s,%s)
               RETURNING id,post_id,author_user_id,parent_comment_id,body,status,created_at""",
            (post_id, uuid.UUID(principal["id"]), body.parentCommentId, content),
        )
        rec = _record(cur, cur.fetchone())
        cur.execute("SELECT display_name FROM auth.users WHERE id=%s", (principal["id"],))
        u_row = cur.fetchone()
        rec["authorDisplayName"] = u_row[0] if u_row else None
        return rec


@router.patch("/posts/{post_id}/comments/{comment_id}")
def update_comment(
    post_id: uuid.UUID,
    comment_id: uuid.UUID,
    body: CreateComment,
    principal: dict[str, Any] = Depends(current_principal),
):
    content = body.body.strip()
    if not content:
        raise HTTPException(status_code=422, detail="Comment cannot be empty")
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        cur.execute(
            """UPDATE community.comments
               SET body=%s, updated_at=now()
               WHERE id=%s AND post_id=%s AND author_user_id=%s
               RETURNING id,post_id,author_user_id,parent_comment_id,body,status,created_at""",
            (content, comment_id, post_id, uuid.UUID(principal["id"])),
        )
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Comment not found")
        return _record(cur, row)


@router.delete("/posts/{post_id}/comments/{comment_id}")
def delete_own_comment(
    post_id: uuid.UUID,
    comment_id: uuid.UUID,
    principal: dict[str, Any] = Depends(current_principal),
):
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        cur.execute(
            """UPDATE community.comments
               SET status='deleted', updated_at=now()
               WHERE id=%s AND post_id=%s AND author_user_id=%s
               RETURNING id,status""",
            (comment_id, post_id, uuid.UUID(principal["id"])),
        )
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Comment not found")
        return _record(cur, row)


@router.post("/reports", status_code=status.HTTP_201_CREATED)
def create_report(body: CreateReport, principal: dict[str, Any] = Depends(current_principal)):
    # Gán giá trị cho table.
    table = "community.posts" if body.subjectType == "post" else "community.comments"
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(f"SELECT id FROM {table} WHERE id=%s", (body.subjectId,))
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if cur.fetchone() is None:
            # Báo lỗi để nơi gọi xử lý.
            raise HTTPException(status_code=404, detail="Reported content not found")
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("INSERT INTO community.content_reports(reporter_user_id,subject_type,subject_id,reason_code,details) VALUES(%s,%s,%s,%s,%s) RETURNING id,status,created_at", (principal["id"], body.subjectType, body.subjectId, body.reasonCode.strip(), body.details))
        # Trả kết quả cho nơi gọi hàm.
        return _record(cur, cur.fetchone())
