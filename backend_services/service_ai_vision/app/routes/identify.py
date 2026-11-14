# Microservice Module: identify.py
# File nay tao API FastAPI, ket hop vit_model.py va matching.py (+ Hybrid VLM) de nhan anh
# va tra ve ket qua dong bo voi Species Catalog.

# Nạp thành phần cần dùng: io.
import io

# Nạp thành phần cần dùng: APIRouter, Depends, File.
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
# Nạp thành phần cần dùng: current_principal.
from app.core.authentication import current_principal

# Nạp thành phần cần dùng: MIN_CONFIDENCE, get_vectors, match_image.
from app.core.matching import MIN_CONFIDENCE, get_vectors, match_image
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
# Nạp thành phần cần dùng: run_in_threadpool.
from starlette.concurrency import run_in_threadpool

# Gán giá trị cho router.
router = APIRouter()


@router.post("/identify")
async def identify_species(file: UploadFile = File(...), principal: dict = Depends(current_principal)):
    # Nạp thành phần cần dùng: Image.
    from PIL import Image

    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho contents.
        contents = await file.read()
        # Gán giá trị cho image.
        image = Image.open(io.BytesIO(contents)).convert("RGB")

        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if is_configured():
            # Gán giá trị cho (best_match_key, confidence, predictions).
            best_match_key, confidence, predictions = await run_in_threadpool(
                identify_remote, contents, file.filename or "wildnote-image.jpg", file.content_type or "image/jpeg"
            )
        else:
            # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
            try:
                # Gán giá trị cho vectors.
                vectors = get_vectors()
            except (FileNotFoundError, ValueError) as exc:
                # Báo lỗi để nơi gọi xử lý.
                raise HTTPException(status_code=503, detail="Local species vector index is missing or invalid.") from exc
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if not vectors:
                # Báo lỗi để nơi gọi xử lý.
                raise HTTPException(status_code=503, detail="Local species vector index is empty.")
            # Gán giá trị cho (best_match_key, confidence, predictions).
            best_match_key, confidence, predictions = await run_in_threadpool(match_image, image, 3)
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if is_vlm_configured():
                # Gán giá trị cho (best_match_key, confidence, predictions).
                best_match_key, confidence, predictions = await run_in_threadpool(
                    refine_with_vlm, image, best_match_key, confidence, predictions, 3
                )
        # Gán giá trị cho matched.
        matched = confidence >= MIN_CONFIDENCE and bool(best_match_key)

        # Trả kết quả cho nơi gọi hàm.
        return {
            "matched": matched,
            "confidence": confidence,
            "speciesKey": best_match_key if matched else None,
            "species_key": best_match_key if matched else None,
            "species": species_details(best_match_key) if matched else None,
            "predictions": enrich_predictions(predictions),
        }
    except HTTPException:
        # Báo lỗi để nơi gọi xử lý.
        raise
    except OnlineProviderError as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=502, detail="Online inference provider failed or returned an unmapped species.") from exc
    except Exception as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=500, detail="Image identification failed.") from exc
