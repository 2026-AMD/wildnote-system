# matching.py — so khop vector anh voi vectors_database.json (lazy load)
#
# ViT va numpy chi duoc import khi goi ham (deferred) -> service van start duoc
# tren may chua co torch (vi du may test CI), va test unit khong keo torch vao.

import json
from pathlib import Path

VECTORS_PATH = Path(__file__).resolve().parents[2] / "data" / "vectors_database.json"
MODEL_VERSION = "vit_b_16"
MIN_CONFIDENCE = 0.60

_extractor = None
_vectors = None


def get_extractor():
    """Khoi tao ViT mot lan duy nhat (torch)."""
    global _extractor
    if _extractor is None:
        from app.core.vit_model import ViTExtractor  # import trong: torch chi load khi can

        _extractor = ViTExtractor()
    return _extractor


def get_vectors():
    """Nap vectors_database.json mot lan duy nhat."""
    global _vectors
    if _vectors is None:
        if not VECTORS_PATH.exists():
            raise FileNotFoundError(f"Khong tim thay vector DB: {VECTORS_PATH}")
        with open(VECTORS_PATH, encoding="utf-8") as f:
            _vectors = json.load(f)
    return _vectors


def find_top_matches(query_vector, database_vectors=None, top_n: int = 3):
    """Tra ve danh sach [(species_key, similarity), ...] giam dan, toi da top_n."""
    import numpy as np  # lazy: chi can khi thuc te so khop

    db = database_vectors if database_vectors is not None else get_vectors()
    q = np.array(query_vector)
    q_norm = np.linalg.norm(q)
    scored = []
    for item in db:
        v = np.array(item["vector"])
        similarity = float(np.dot(q, v) / (q_norm * np.linalg.norm(v)))
        key = str(item.get("species_id") or item.get("id"))
        scored.append((key, similarity))
    scored.sort(key=lambda pair: pair[1], reverse=True)
    return scored[:top_n]


def match_image(pil_image, top_n: int = 3):
    """Anh PIL -> (best_key, best_score, [{species_key, similarity}, ...])."""
    query_vector = get_extractor().extract_vector(pil_image)
    top = find_top_matches(query_vector, top_n=top_n)
    if not top:
        return None, -1.0, []
    best_key, best_score = top[0]
    predictions = [
        {"species_key": key, "similarity": score} for key, score in top
    ]
    return best_key, float(best_score), predictions
