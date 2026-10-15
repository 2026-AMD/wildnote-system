# Microservice Module: identify.py
#File này tạo API FastAPI, kết nối vit_model.py và pgvector_search.py lại để nhận ảnh và trả về kết quả:
import io
import json
import os
from fastapi import APIRouter, UploadFile, File, HTTPException
from PIL import Image
from app.core.vit_model import ViTExtractor
from app.db.pgvector_search import find_best_match

router = APIRouter()
ai_extractor = ViTExtractor()

# Load vectors database khi khởi động service
VECTOR_DB_PATH = os.path.join(os.path.dirname(__file__), "../../data/vectors_database.json")
database_vectors = []

if os.path.exists(VECTOR_DB_PATH):
    with open(VECTOR_DB_PATH, "r", encoding="utf-8") as f:
        database_vectors = json.load(f)
    print(f"🎉 Đã nạp thành công {len(database_vectors)} vectors vào service_ai_vision!")

@router.post("/identify")
async def identify_species(file: UploadFile = File(...)):
    if not database_vectors:
        raise HTTPException(status_code=500, detail="Vector database chưa sẵn sàng.")
    try:
        contents = await file.read()
        image = Image.open(io.BytesIO(contents)).convert("RGB")
        
        # 1. Trích xuất vector
        query_vector = ai_extractor.extract_vector(image)
        
        # 2. So khớp vector
        best_match_key, confidence = find_best_match(query_vector, database_vectors)
        
        # 3. Ngưỡng tin cậy
        if confidence < 0.60 or not best_match_key:
            return {"matched": False, "confidence": confidence}
            
        return {
            "matched": True,
            "confidence": confidence,
            "species_key": best_match_key
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))