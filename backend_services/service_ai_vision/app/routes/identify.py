# Microservice Module: identify.py
# File nay tao API FastAPI, ket hop vit_model.py va matching.py (+ Hybrid VLM) de nhan anh
# va tra ve ket qua dong bo voi Species Catalog.

import io

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from app.core.authentication import current_principal

from app.core.matching import MIN_CONFIDENCE, get_vectors, match_image
from app.core.species_catalog import enrich_predictions, species_details
from app.core.online_provider import (
    OnlineProviderError,
    identify_remote,
    is_configured,
    is_vlm_configured,
    refine_with_vlm,
)
from starlette.concurrency import run_in_threadpool

router = APIRouter()


@router.post("/identify")
async def identify_species(file: UploadFile = File(...), principal: dict = Depends(current_principal)):
    from PIL import Image

    try:
        contents = await file.read()
        image = Image.open(io.BytesIO(contents)).convert("RGB")

        if is_configured():
            best_match_key, confidence, predictions = await run_in_threadpool(
                identify_remote, contents, file.filename or "wildnote-image.jpg", file.content_type or "image/jpeg"
            )
        else:
            try:
                vectors = get_vectors()
            except (FileNotFoundError, ValueError) as exc:
                raise HTTPException(status_code=503, detail="Local species vector index is missing or invalid.") from exc
            if not vectors:
                raise HTTPException(status_code=503, detail="Local species vector index is empty.")
            best_match_key, confidence, predictions = await run_in_threadpool(match_image, image, 3)
            if is_vlm_configured():
                best_match_key, confidence, predictions = await run_in_threadpool(
                    refine_with_vlm, image, best_match_key, confidence, predictions, 3
                )
        matched = confidence >= MIN_CONFIDENCE and bool(best_match_key)

        return {
            "matched": matched,
            "confidence": confidence,
            "speciesKey": best_match_key if matched else None,
            "species_key": best_match_key if matched else None,
            "species": species_details(best_match_key) if matched else None,
            "predictions": enrich_predictions(predictions),
        }
    except HTTPException:
        raise
    except OnlineProviderError as exc:
        raise HTTPException(status_code=502, detail="Online inference provider failed or returned an unmapped species.") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Image identification failed.") from exc
