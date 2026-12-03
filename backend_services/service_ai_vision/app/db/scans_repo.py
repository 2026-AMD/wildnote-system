# scans_repo.py — ghi lich su scan + image binary vao ai_vision.scans + ai_vision.scan_predictions
#
# Chi duoc goi khi co request that (khong ghi DB trong test: test mock module nay).
# Quy uoc: khong FK xuyen schema -> user_id/ species_key luu tham chieu thuan (UUID/ VARCHAR).

# Nạp thành phần cần dùng: uuid.
import uuid
# Nạp thành phần cần dùng: Any, Iterable.
from typing import Any, Iterable

# Nạp thành phần cần dùng: psycopg.
import psycopg

# Nạp thành phần cần dùng: get_dsn.
from app.core.config import get_dsn


# Định nghĩa hàm _ensure_scan_image_columns và các bước xử lý của hàm.
def _ensure_scan_image_columns(cur) -> None:
    """Dam bao bang ai_vision.scans da co cot image_data va image_mime_type."""
    cur.execute(
        """SELECT count(*) FROM information_schema.columns
           WHERE table_schema='ai_vision'
             AND table_name='scans'
             AND column_name IN ('image_data', 'image_mime_type')"""
    )
    if cur.fetchone()[0] >= 2:
        return
    try:
        cur.execute("SAVEPOINT sp_scan_img_cols")
        cur.execute(
            """ALTER TABLE ai_vision.scans
               ADD COLUMN IF NOT EXISTS image_data BYTEA,
               ADD COLUMN IF NOT EXISTS image_mime_type VARCHAR(64)"""
        )
        cur.execute("RELEASE SAVEPOINT sp_scan_img_cols")
    except psycopg.Error:
        cur.execute("ROLLBACK TO SAVEPOINT sp_scan_img_cols")


# Định nghĩa hàm insert_scan và các bước xử lý của hàm.
def insert_scan(
    conn,
    user_id: uuid.UUID | None,
    image_object_key: str,
    model_version: str,
    selected_species_key: str | None,
    match_score: float | None,
    status: str = "completed",
    image_data: bytes | None = None,
    image_mime_type: str | None = None,
) -> uuid.UUID:
    # Gán giá trị cho scan_id.
    scan_id = uuid.uuid4()
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with conn.cursor() as cur:
        _ensure_scan_image_columns(cur)
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            """
            INSERT INTO ai_vision.scans (
                id, user_id, image_object_key, image_data, image_mime_type,
                status, model_version, selected_species_key, match_score, completed_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, now())
            """,
            (
                scan_id,
                user_id,
                image_object_key,
                image_data,
                image_mime_type,
                status,
                model_version,
                selected_species_key,
                match_score,
            ),
        )
    # Trả kết quả cho nơi gọi hàm.
    return scan_id


# Định nghĩa hàm insert_predictions và các bước xử lý của hàm.
def insert_predictions(
    conn,
    scan_id: uuid.UUID,
    predictions: Iterable[tuple[str, float]],
    model_version: str,
) -> int:
    # Gán giá trị cho rows.
    rows = [
        (scan_id, species_key, float(score), model_version)
        for species_key, score in predictions
    ]
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not rows:
        # Trả kết quả cho nơi gọi hàm.
        return 0
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with conn.cursor() as cur:
        # Gọi cur.executemany để thực hiện bước xử lý.
        cur.executemany(
            """
            INSERT INTO ai_vision.scan_predictions (
                scan_id, species_key, similarity_score, model_version
            ) VALUES (%s, %s, %s, %s)
            """,
            rows,
        )
    # Trả kết quả cho nơi gọi hàm.
    return len(rows)


# Định nghĩa hàm record_scan và các bước xử lý của hàm.
def record_scan(
    user_id: uuid.UUID | None,
    image_object_key: str,
    model_version: str,
    top_matches: list[tuple[str, float]],
    min_confidence: float,
    image_data: bytes | None = None,
    image_mime_type: str | None = None,
) -> uuid.UUID:
    """Ghi 1 scan + cac prediction. Return scan_id. Bat buoc DB phai ket noi duoc."""
    # Gán giá trị cho (best_key, best_score).
    best_key, best_score = (top_matches[0] if top_matches else (None, None))
    # Gán giá trị cho matched.
    matched = best_key is not None and best_score is not None and best_score >= min_confidence

    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        # Gán giá trị cho scan_id.
        scan_id = insert_scan(
            conn,
            user_id=user_id,
            image_object_key=image_object_key,
            model_version=model_version,
            selected_species_key=best_key if matched else None,
            match_score=float(best_score) if best_score is not None else None,
            status="completed" if matched else "no_match",
            image_data=image_data,
            image_mime_type=image_mime_type,
        )
        # Gọi insert_predictions để thực hiện bước xử lý.
        insert_predictions(conn, scan_id, top_matches, model_version)
        # conn context manager = commit tu dong
    return scan_id
