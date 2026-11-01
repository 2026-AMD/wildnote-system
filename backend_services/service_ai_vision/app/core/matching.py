# matching.py — Bộ nhận diện loài đa góc nhìn (Multi-View ViT-B/16 + Whitened Cosine + Ridge Classifier + Prototypes)
#
# ViT và numpy chỉ được import khi gọi hàm (deferred) -> service vẫn start được
# trên máy chưa có torch (ví dụ máy test CI), và unit test không kéo torch vào.

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

VECTORS_PATH = Path(__file__).resolve().parents[2] / "data" / "vectors_database.json"
TRAINED_NPZ_PATH = Path(__file__).resolve().parents[2] / "data" / "trained_classifier.npz"
MODEL_VERSION = "vit_b_16_hybrid_v2"
MIN_CONFIDENCE = 0.45

_extractor = None
_vectors = None
_trained_index: dict[str, Any] | None = None


def get_extractor():
    """Khởi tạo ViT một lần duy nhất (torch)."""
    global _extractor
    if _extractor is None:
        from app.core.vit_model import ViTExtractor

        _extractor = ViTExtractor()
    return _extractor


def get_vectors():
    """Nạp vectors_database.json hoặc metadata từ trained_classifier.npz."""
    global _vectors
    if _vectors is None:
        if not VECTORS_PATH.exists():
            raise FileNotFoundError(f"Khong tim thay vector DB: {VECTORS_PATH}")
        with open(VECTORS_PATH, encoding="utf-8") as f:
            _vectors = json.load(f)
    return _vectors


def get_trained_index() -> dict[str, Any] | None:
    """Nạp mô hình đã huấn luyện (trained_classifier.npz) vào RAM để truy vấn siêu tốc bằng ma trận."""
    global _trained_index
    if _trained_index is not None:
        return _trained_index
    if not TRAINED_NPZ_PATH.exists():
        return None

    import numpy as np

    data = np.load(TRAINED_NPZ_PATH, allow_pickle=False)
    classes = [str(c) for c in data["classes"].tolist()]
    yi = data["yi"].astype(np.int32)
    class_indices = [np.where(yi == idx)[0] for idx in range(len(classes))]

    _trained_index = {
        "classes": classes,
        "mean_vec": data["mean_vec"].astype(np.float32),
        "std_vec": data["std_vec"].astype(np.float32),
        "prototypes": data["prototypes"].astype(np.float32),
        "W": data["W"].astype(np.float32),
        "b": data["b"].astype(np.float32),
        "X_whitened": data["X_whitened"].astype(np.float32),
        "X_norm": data["X_norm"].astype(np.float32),
        "yi": yi,
        "class_indices": class_indices,
    }
    return _trained_index


def _calibrate_confidence(raw_sim: float, margin: float) -> float:
    """Chuẩn hóa điểm tương đồng Cosine của ViT-B/16 (thường nằm trong khoảng 0.45 - 0.80 cho ảnh thật)
    sang thang độ tin cậy trực quan [0.0, 0.99] nhưng vẫn giữ tính phân loại chặt chẽ.
    """
    if raw_sim <= 0.25:
        return max(0.0, float(raw_sim))
    boost = min(0.20, max(0.0, (raw_sim - 0.36) * 0.45) + max(0.0, margin * 0.75))
    calibrated = min(0.99, float(raw_sim + boost))
    return round(calibrated, 4)


def _score_vector_with_trained_index(query_vector, idx_data: dict[str, Any], top_n: int = 3) -> list[tuple[str, float]]:
    import numpy as np

    q = np.asarray(query_vector, dtype=np.float32).reshape(-1)
    q_norm_val = float(np.linalg.norm(q))
    if q_norm_val <= 1e-8 or q.shape[0] != idx_data["mean_vec"].shape[0]:
        return []

    q_unit = q / q_norm_val
    q_white = (q_unit - idx_data["mean_vec"]) / idx_data["std_vec"]
    q_white_norm = float(np.linalg.norm(q_white))
    if q_white_norm > 1e-8:
        q_white = q_white / q_white_norm

    raw_sims = idx_data["X_norm"] @ q_unit
    white_sims = idx_data["X_whitened"] @ q_white
    proto_sims = idx_data["prototypes"] @ q_white
    ridge_logits = idx_data["W"].T @ q_white

    classes = idx_data["classes"]
    class_indices = idx_data["class_indices"]
    species_scores: list[tuple[str, float, float]] = []

    for c_idx, sp_key in enumerate(classes):
        rows = class_indices[c_idx]
        if rows.size == 0:
            continue
        c_raw = raw_sims[rows]
        c_white = white_sims[rows]

        raw_max = float(np.max(c_raw))
        white_max = float(np.max(c_white))
        if c_raw.size >= 3:
            top3_raw = float(np.mean(np.partition(c_raw, -3)[-3:]))
        else:
            top3_raw = float(np.mean(c_raw))

        proto_s = float(proto_sims[c_idx])
        ridge_s = float(ridge_logits[c_idx])

        # Điểm tổng hợp kết hợp: mẫu gần nhất (raw & whitened) + trung bình Top-3 kNN + Prototype + Ridge
        combined = (
            0.62 * raw_max
            + 0.16 * white_max
            + 0.12 * top3_raw
            + 0.06 * proto_s
            + 0.04 * ridge_s
        )
        species_scores.append((sp_key, combined, raw_max))

    species_scores.sort(key=lambda item: item[1], reverse=True)
    if not species_scores:
        return []

    top1_combined = species_scores[0][1]
    top2_combined = species_scores[1][1] if len(species_scores) > 1 else 0.0
    margin = max(0.0, top1_combined - top2_combined)

    results: list[tuple[str, float]] = []
    for rank, (sp_key, combined, raw_max) in enumerate(species_scores[:top_n]):
        rank_margin = margin if rank == 0 else 0.0
        conf = _calibrate_confidence(max(raw_max, combined), rank_margin)
        results.append((sp_key, conf))
    results.sort(key=lambda pair: pair[1], reverse=True)
    return results


def find_top_matches(query_vector, database_vectors=None, top_n: int = 3):
    """Trả về danh sách [(species_key, similarity), ...] giảm dần, tối đa top_n (không trùng lặp loài)."""
    import numpy as np

    # Nếu không truyền database_vectors tùy chỉnh -> ưu tiên bộ phân loại đã huấn luyện
    if database_vectors is None:
        trained = get_trained_index()
        if trained is not None:
            return _score_vector_with_trained_index(query_vector, trained, top_n=top_n)

    db = database_vectors if database_vectors is not None else get_vectors()
    q = np.array(query_vector, dtype=float)
    q_norm = np.linalg.norm(q)
    best_by_species: dict[str, float] = {}
    for item in db:
        v = np.array(item.get("vector", []), dtype=float)
        if v.shape != q.shape or q_norm <= 0:
            continue
        v_norm = np.linalg.norm(v)
        if v_norm <= 0:
            continue
        similarity = float(np.dot(q, v) / (q_norm * v_norm))
        key = str(item.get("species_id") or item.get("id"))
        if key not in best_by_species or similarity > best_by_species[key]:
            best_by_species[key] = similarity
    scored = sorted(best_by_species.items(), key=lambda pair: pair[1], reverse=True)
    return scored[:top_n]


def match_image(pil_image, top_n: int = 3):
    """Ảnh PIL -> (best_key, best_score, [{species_key, similarity}, ...]).
    Tự động quét qua các góc nhìn (Multi-View & Viewfinder Orientation Correction)
    để chọn góc có độ tin cậy và độ phân biệt loài cao nhất.
    """
    from app.core.vit_model import generate_candidate_views

    extractor = get_extractor()
    views = generate_candidate_views(pil_image)

    if hasattr(extractor, "extract_vectors_batch") and len(views) > 1:
        vectors = extractor.extract_vectors_batch(views)
    else:
        vectors = [extractor.extract_vector(pil_image)]

    best_top: list[tuple[str, float]] = []
    best_selection_metric = -999.0

    for vec in vectors:
        top = find_top_matches(vec, top_n=top_n)
        if not top:
            continue
        top1_score = top[0][1]
        top2_score = top[1][1] if len(top) > 1 else 0.0
        margin = top1_score - top2_score
        metric = top1_score + 0.50 * margin
        if metric > best_selection_metric:
            best_selection_metric = metric
            best_top = top

    if not best_top:
        return None, -1.0, []

    best_key, best_score = best_top[0]
    predictions = [
        {"species_key": key, "similarity": float(score)} for key, score in best_top
    ]
    return best_key, float(best_score), predictions
