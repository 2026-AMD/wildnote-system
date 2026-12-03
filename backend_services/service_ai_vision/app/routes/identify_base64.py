# Microservice Module: identify_base64.py
# Nhan anh Base64 tu Mobile App (JSON), trich vector ViT da goc nhin + Hybrid VLM,
# LUU anh + ghi lich su scan vao PostgreSQL, va tra ve ket qua dong bo voi Species Catalog.

# Nạp thành phần cần dùng: base64.
import base64
# Nạp thành phần cần dùng: binascii.
import binascii
# Nạp thành phần cần dùng: io.
import io
# Nạp thành phần cần dùng: UUID.
from uuid import UUID

# Nạp thành phần cần dùng: APIRouter, Depends, HTTPException.
from fastapi import APIRouter, Depends, HTTPException
# Nạp thành phần cần dùng: current_principal.
from app.core.authentication import current_principal
# Nạp thành phần cần dùng: BaseModel, Field.
from pydantic import BaseModel, Field

# Nạp thành phần cần dùng: storage.
from app.core import storage
# Nạp thành phần cần dùng: MIN_CONFIDENCE, MODEL_VERSION, get_vectors.
from app.core.matching import MIN_CONFIDENCE, MODEL_VERSION, get_vectors, match_image
# Nạp thành phần cần dùng: enrich_predictions, species_details.
from app.core.species_catalog import enrich_predictions, species_details
# Nạp thành phần cần dùng: OnlineProviderError, identify_remote, is_configured.
from app.core.online_provider import (
    OnlineProviderError,
    identify_remote,
    is_configured,
    is_vlm_configured,
    refine_with_vlm,
)
# Nạp thành phần cần dùng: scans_repo.
from app.db import scans_repo

# Gán giá trị cho router.
router = APIRouter()

# Gán giá trị cho TOP_N.
TOP_N = 3


# Định nghĩa lớp IdentifyBase64Request để nhóm dữ liệu và hành vi liên quan.
class IdentifyBase64Request(BaseModel):
    # Gán giá trị cho image_base64.
    image_base64: str = Field(
        min_length=16,
        max_length=16_000_000,
        description="Anh Base64 (co the kem prefix data:image/...;base64,)",
    )
    # Gán giá trị cho user_id.
    user_id: UUID | None = Field(
        default=None,
        description="UUID user dang dang nhap (neu co) de ghi vao lich su scan",
    )


# Định nghĩa hàm decode_base64_image và các bước xử lý của hàm.
def decode_base64_image(raw: str) -> bytes:
    """Base64 -> bytes anh. Chi dung thu vien chuan (test duoc, khong can PIL)."""
    # Gán giá trị cho s.
    s = raw.strip()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if s.lower().startswith("data:") and "," in s:
        # Gán giá trị cho s.
        s = s.split(",", 1)[1]
    # Gán giá trị cho s.
    s = "".join(s.split())  # bo xuong dong/ khoang trang
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho data.
        data = base64.b64decode(s, validate=True)
    except (binascii.Error, ValueError) as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise ValueError(f"base64 khong hop le: {exc}") from exc
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not data:
        # Báo lỗi để nơi gọi xử lý.
        raise ValueError("anh rong")
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if len(data) > storage.MAX_IMAGE_BYTES:
        # Báo lỗi để nơi gọi xử lý.
        raise ValueError(f"anh qua lon (toi da {storage.MAX_IMAGE_BYTES // (1024 * 1024)}MB)")
    # Trả kết quả cho nơi gọi hàm.
    return data


# Định nghĩa hàm open_pil_image và các bước xử lý của hàm.
def open_pil_image(data: bytes):
    """Bytes -> PIL RGB image (lazy import PIL de test khong keo pillow)."""
    # Nạp thành phần cần dùng: Image.
    from PIL import Image

    # Trả kết quả cho nơi gọi hàm.
    return Image.open(io.BytesIO(data)).convert("RGB")


@router.post("/identify/base64")
def identify_base64(body: IdentifyBase64Request, principal: dict = Depends(current_principal)):
    # Gán giá trị cho principal_id.
    principal_id = UUID(principal['id'])
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if body.user_id is not None and body.user_id != principal_id:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=403, detail='Cannot create a scan for another user')
    # 1. Giai ma & kiem tra anh
    try:
        # Gán giá trị cho raw.
        raw = decode_base64_image(body.image_base64)
    except ValueError as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=400, detail=f"IMAGE_INVALID: {exc}") from exc

    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho image.
        image = open_pil_image(raw)
    except Exception as exc:  # noqa: BLE001 - PIL loi nghiep vu khong chi ro
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(
            status_code=400, detail="IMAGE_INVALID: khong mo duoc anh"
        ) from exc

    # 2. Remote model when configured; otherwise local Multi-View ViT + Hybrid VLM verification.
    try:
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if is_configured():
            # Gán giá trị cho (best_key, confidence, predictions).
            best_key, confidence, predictions = identify_remote(raw, "wildnote-image.jpg", "image/jpeg")
        else:
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if not get_vectors():
                # Báo lỗi để nơi gọi xử lý.
                raise HTTPException(status_code=503, detail="Online species vector index is not configured yet.")
            # Gán giá trị cho (best_key, confidence, predictions).
            best_key, confidence, predictions = match_image(image, top_n=TOP_N)
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if is_vlm_configured():
                # Gán giá trị cho (best_key, confidence, predictions).
                best_key, confidence, predictions = refine_with_vlm(
                    image, best_key, confidence, predictions, top_n=TOP_N
                )
    except OnlineProviderError as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=502, detail="Online inference provider failed or returned an unmapped species.") from exc
    except HTTPException:
        # Báo lỗi để nơi gọi xử lý.
        raise
    except Exception as exc:  # noqa: BLE001
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=500, detail="Image identification failed.") from exc

    # 3. Chuan bi metadata anh + ghi anh BYTEA va lich su scan vao PostgreSQL
    try:
        # Gán giá trị cho (object_key, image_mime).
        object_key, image_mime = storage.prepare_scan_image(raw)
    except ValueError as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=400, detail=f"IMAGE_INVALID: {exc}") from exc

    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho scan_id.
        scan_id = scans_repo.record_scan(
            user_id=principal_id,
            image_object_key=object_key,
            model_version=MODEL_VERSION,
            top_matches=[
                (p["species_key"], p["similarity"]) for p in predictions
            ],
            min_confidence=MIN_CONFIDENCE,
            image_data=raw,
            image_mime_type=image_mime,
        )
    except Exception as exc:  # noqa: BLE001 - loi DB phai ro cho client biet
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(
            status_code=500, detail=f"KHONG_LUU_DUOC_SCAN: {exc}"
        ) from exc

    # 4. Tra ve
    matched = bool(best_key) and confidence >= MIN_CONFIDENCE
    # Trả kết quả cho nơi gọi hàm.
    return {
        "scanId": str(scan_id),
        "scan_id": str(scan_id),
        "imageUrl": f"/scans/{scan_id}/image",
        "image_url": f"/scans/{scan_id}/image",
        "matched": matched,
        "confidence": confidence,
        "speciesKey": best_key if matched else None,
        "species_key": best_key if matched else None,
        "species": species_details(best_key) if matched else None,
        "predictions": enrich_predictions(predictions),
    }
