# Microservice Module: identify.py
# File nay tao API FastAPI, ket hop vit_model.py va pgvector_search.py de nhan anh
# va tra ve ket qua.
# (Da refactor: ViT + vector DB duoc nap qua app.core.matching (lazy) —
#  contract API GIU NGUYEN: POST /identify -> {matched, confidence, species_key})

import io

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.core.matching import MIN_CONFIDENCE, get_vectors, match_image

router = APIRouter()


@router.post("/identify")
async def identify_species(file: UploadFile = File(...)):
    from PIL import Image  # lazy: chi import khi co request that

    if not get_vectors():
        raise HTTPException(status_code=500, detail="Vector database chua san sang.")
    try:
        contents = await file.read()
        image = Image.open(io.BytesIO(contents)).convert("RGB")

        # 1. Trich vector + so khop cosine (top-1)
        best_match_key, confidence, _ = match_image(image, top_n=1)

        # 2. Nguong tin cậy
        if confidence < MIN_CONFIDENCE or not best_match_key:
            return {"matched": False, "confidence": confidence}

        return {
            "matched": True,
            "confidence": confidence,
            "species_key": best_match_key,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
