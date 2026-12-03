"""Idempotently backfill existing local disk uploads into PostgreSQL BYTEA columns."""
from __future__ import annotations

import mimetypes
import sys
from pathlib import Path

import psycopg

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "backend_services" / "service_biodiversity"))

from app.core.config import get_dsn  # noqa: E402


def detect_mime(data: bytes, filename: str | None = None) -> str:
    """Detect image MIME type from magic bytes, falling back to filename extension or image/jpeg."""
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if filename:
        guessed = mimetypes.guess_type(filename)[0]
        if guessed and guessed.startswith("image/"):
            return guessed
    return "image/jpeg"


def backfill_table(
    cur: psycopg.Cursor,
    *,
    label: str,
    select_sql: str,
    update_sql: str,
    base_dir: Path,
    null_count_sql: str,
) -> tuple[str, int, int, int]:
    """Migrate rows with NULL image_data from base_dir into PostgreSQL."""
    cur.execute(select_sql)
    pending = cur.fetchall()
    migrated = 0
    missing_files: list[str] = []

    for row_id, object_key in pending:
        if not object_key:
            continue
        file_path = (base_dir / object_key).resolve()
        if not file_path.is_relative_to(base_dir.resolve()) or not file_path.is_file():
            missing_files.append(str(object_key))
            continue
        data = file_path.read_bytes()
        mime = detect_mime(data, file_path.name)
        cur.execute(update_sql, (data, mime, row_id))
        migrated += 1

    cur.execute(null_count_sql)
    remaining_null = cur.fetchone()[0]
    if missing_files:
        print(f"[WARN] {label}: missing files on disk: {missing_files[:10]}")
    return label, len(pending), migrated, remaining_null


def main() -> int:
    bio_dir = REPO_ROOT / "backend_services" / "service_biodiversity" / "uploads"
    comm_dir = REPO_ROOT / "backend_services" / "service_community" / "uploads" / "posts"
    ai_dir = REPO_ROOT / "backend_services" / "service_ai_vision" / "uploads"

    specs = [
        dict(
            label="community.post_media",
            select_sql="SELECT id, object_key FROM community.post_media WHERE image_data IS NULL",
            update_sql="UPDATE community.post_media SET image_data=%s, mime_type=%s WHERE id=%s",
            base_dir=comm_dir,
            null_count_sql="SELECT count(*) FROM community.post_media WHERE image_data IS NULL",
        ),
        dict(
            label="biodiversity.species_media",
            select_sql="SELECT id, object_key FROM biodiversity.species_media WHERE image_data IS NULL",
            update_sql="UPDATE biodiversity.species_media SET image_data=%s, mime_type=%s WHERE id=%s",
            base_dir=bio_dir,
            null_count_sql="SELECT count(*) FROM biodiversity.species_media WHERE image_data IS NULL",
        ),
        dict(
            label="biodiversity.species_proposals",
            select_sql=(
                "SELECT id, image_object_key FROM biodiversity.species_proposals "
                "WHERE image_object_key IS NOT NULL AND image_data IS NULL"
            ),
            update_sql=(
                "UPDATE biodiversity.species_proposals "
                "SET image_data=%s, image_mime_type=%s WHERE id=%s"
            ),
            base_dir=bio_dir,
            null_count_sql=(
                "SELECT count(*) FROM biodiversity.species_proposals "
                "WHERE image_object_key IS NOT NULL AND image_data IS NULL"
            ),
        ),
        dict(
            label="ai_vision.scans",
            select_sql="SELECT id, image_object_key FROM ai_vision.scans WHERE image_data IS NULL",
            update_sql="UPDATE ai_vision.scans SET image_data=%s, image_mime_type=%s WHERE id=%s",
            base_dir=ai_dir,
            null_count_sql="SELECT count(*) FROM ai_vision.scans WHERE image_data IS NULL",
        ),
    ]

    results: list[tuple[str, int, int, int]] = []
    with psycopg.connect(get_dsn(), connect_timeout=15) as conn:
        with conn.cursor() as cur:
            for spec in specs:
                results.append(backfill_table(cur, **spec))
        conn.commit()

    print(f"{'Table':<34} {'Pending':>8} {'Migrated':>10} {'Remaining NULL':>16}")
    print("-" * 72)
    total_remaining = 0
    for label, pending, migrated, remaining_null in results:
        total_remaining += remaining_null
        print(f"{label:<34} {pending:>8} {migrated:>10} {remaining_null:>16}")

    return 0 if total_remaining == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
