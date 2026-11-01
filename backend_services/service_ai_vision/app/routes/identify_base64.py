# Microservice Module: identify_base64.py
# Nhan anh Base64 tu Mobile App (JSON), trich vector ViT da goc nhin + Hybrid VLM,
# LUU anh + ghi lich su scan vao PostgreSQL, va tra ve ket qua dong bo voi Species Catalog.

import base64
import binascii
import io
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from app.core.authentication import current_principal
from pydantic import BaseModel, Field

from app.core import storage
from app.core.matching import MIN_CONFIDENCE, MODEL_VERSION, get_vectors, match_image
from app.core.species_catalog import enrich_predictions, species_details
from app.core.online_provider import (
    OnlineProviderError,
    identify_remote,
    is_configured,
    is_vlm_configured,
    refine_with_vlm,
)
from app.db import scans_repo

router = APIRouter()

TOP_N = 3


class IdentifyBase64Request(BaseModel):
    image_base64: str = Field(
        min_length=16,
        max_length=16_000_000,
        description="Anh Base64 (co the kem prefix data:image/...;base64,)",
    )
    user_id: UUID | None = Field(
        default=None,
        description="UUID user dang dang nhap (neu co) de ghi vao lich su scan",
    )


def decode_base64_image(raw: str) -> bytes:
    """Base64 -> bytes anh. Chi dung thu vien chuan (test duoc, khong can PIL)."""
    s = raw.strip()
    if s.lower().startswith("data:") and "," in s:
        s = s.split(",", 1)[1]
    s = "".join(s.split())  # bo xuong dong/ khoang trang
    try:
        data = base64.b64decode(s, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError(f"base64 khong hop le: {exc}") from exc
    if not data:
        raise ValueError("anh rong")
    if len(data) > storage.MAX_IMAGE_BYTES:
        raise ValueError(f"anh qua lon (toi da {storage.MAX_IMAGE_BYTES // (1024 * 1024)}MB)")
    return data


def open_pil_image(data: bytes):
    """Bytes -> PIL RGB image (lazy import PIL de test khong keo pillow)."""
    from PIL import Image

    return Image.open(io.BytesIO(data)).convert("RGB")


@router.post("/identify/base64")
def identify_base64(body: IdentifyBase64Request, principal: dict = Depends(current_principal)):
    principal_id = UUID(principal['id'])
    if body.user_id is not None and body.user_id != principal_id:
        raise HTTPException(status_code=403, detail='Cannot create a scan for another user')
    # 1. Giai ma & kiem tra anh
    try:
        raw = decode_base64_image(body.image_base64)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"IMAGE_INVALID: {exc}") from exc

    try:
        image = open_pil_image(raw)
    except Exception as exc:  # noqa: BLE001 - PIL loi nghiep vu khong chi ro
        raise HTTPException(
            status_code=400, detail="IMAGE_INVALID: khong mo duoc anh"
        ) from exc

    # 2. Remote model when configured; otherwise local Multi-View ViT + Hybrid VLM verification.
    try:
        if is_configured():
            best_key, confidence, predictions = identify_remote(raw, "wildnote-image.jpg", "image/jpeg")
        else:
            if not get_vectors():
                raise HTTPException(status_code=503, detail="Online species vector index is not configured yet.")
            best_key, confidence, predictions = match_image(image, top_n=TOP_N)
            if is_vlm_configured():
                best_key, confidence, predictions = refine_with_vlm(
                    image, best_key, confidence, predictions, top_n=TOP_N
                )
    except OnlineProviderError as exc:
        raise HTTPException(status_code=502, detail="Online inference provider failed or returned an unmapped species.") from exc
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail="Image identification failed.") from exc

    # 3. Luu anh (object_key) + ghi lich su scan vao PostgreSQL
    try:
        object_key = storage.save_image(raw)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"IMAGE_INVALID: {exc}") from exc

    try:
        scan_id = scans_repo.record_scan(
            user_id=principal_id,
            image_object_key=object_key,
            model_version=MODEL_VERSION,
            top_matches=[
                (p["species_key"], p["similarity"]) for p in predictions
            ],
            min_confidence=MIN_CONFIDENCE,
        )
    except Exception as exc:  # noqa: BLE001 - loi DB phai ro cho client biet
        raise HTTPException(
            status_code=500, detail=f"KHONG_LUU_DUOC_SCAN: {exc}"
        ) from exc

    # 4. Tra ve
    matched = bool(best_key) and confidence >= MIN_CONFIDENCE
    return {
        "scanId": str(scan_id),
        "scan_id": str(scan_id),
        "matched": matched,
        "confidence": confidence,
        "speciesKey": best_key if matched else None,
        "species_key": best_key if matched else None,
        "species": species_details(best_key) if matched else None,
        "predictions": enrich_predictions(predictions),
    }
