# scans_repo.py — ghi lich su scan vao ai_vision.scans + ai_vision.scan_predictions
#
# Chi duoc goi khi co request that (khong ghi DB trong test: test mock module nay).
# Quy uoc: khong FK xuyen schema -> user_id/ species_key luu tham chieu thuan (UUID/ VARCHAR).

import uuid
from typing import Any, Iterable

import psycopg

from app.core.config import get_dsn


def insert_scan(
    conn,
    user_id: uuid.UUID | None,
    image_object_key: str,
    model_version: str,
    selected_species_key: str | None,
    match_score: float | None,
    status: str = "completed",
) -> uuid.UUID:
    scan_id = uuid.uuid4()
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO ai_vision.scans (
                id, user_id, image_object_key, status, model_version,
                selected_species_key, match_score, completed_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, now())
            """,
            (
                scan_id,
                user_id,
                image_object_key,
                status,
                model_version,
                selected_species_key,
                match_score,
            ),
        )
    return scan_id


def insert_predictions(
    conn,
    scan_id: uuid.UUID,
    predictions: Iterable[tuple[str, float]],
    model_version: str,
) -> int:
    rows = [
        (scan_id, species_key, float(score), model_version)
        for species_key, score in predictions
    ]
    if not rows:
        return 0
    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO ai_vision.scan_predictions (
                scan_id, species_key, similarity_score, model_version
            ) VALUES (%s, %s, %s, %s)
            """,
            rows,
        )
    return len(rows)


def record_scan(
    user_id: uuid.UUID | None,
    image_object_key: str,
    model_version: str,
    top_matches: list[tuple[str, float]],
    min_confidence: float,
) -> uuid.UUID:
    """Ghi 1 scan + cac prediction. Return scan_id. Bat buoc DB phai ket noi duoc."""
    best_key, best_score = (top_matches[0] if top_matches else (None, None))
    matched = best_key is not None and best_score is not None and best_score >= min_confidence

    with psycopg.connect(get_dsn(), connect_timeout=10) as conn:
        scan_id = insert_scan(
            conn,
            user_id=user_id,
            image_object_key=image_object_key,
            model_version=model_version,
            selected_species_key=best_key if matched else None,
            match_score=float(best_score) if best_score is not None else None,
            status="completed" if matched else "no_match",
        )
        insert_predictions(conn, scan_id, top_matches, model_version)
        # conn context manager = commit tu dong
    return scan_id
