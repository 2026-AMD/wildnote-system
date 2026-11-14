# matching.py — Bộ nhận diện loài đa góc nhìn (Multi-View ViT-B/16 + Whitened Cosine + Ridge Classifier + Prototypes)
#
# ViT và numpy chỉ được import khi gọi hàm (deferred) -> service vẫn start được
# trên máy chưa có torch (ví dụ máy test CI), và unit test không kéo torch vào.

# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: json.
import json
# Nạp thành phần cần dùng: Path.
from pathlib import Path
# Nạp thành phần cần dùng: Any.
from typing import Any

# Gán giá trị cho VECTORS_PATH.
VECTORS_PATH = Path(__file__).resolve().parents[2] / "data" / "vectors_database.json"
# Gán giá trị cho TRAINED_NPZ_PATH.
TRAINED_NPZ_PATH = Path(__file__).resolve().parents[2] / "data" / "trained_classifier.npz"
# Gán giá trị cho MODEL_VERSION.
MODEL_VERSION = "vit_b_16_hybrid_v2"
# Gán giá trị cho MIN_CONFIDENCE.
MIN_CONFIDENCE = 0.45

# Gán giá trị cho _extractor.
_extractor = None
# Gán giá trị cho _vectors.
_vectors = None
# Gán giá trị cho _trained_index.
_trained_index: dict[str, Any] | None = None


# Định nghĩa hàm get_extractor và các bước xử lý của hàm.
def get_extractor():
    """Khởi tạo ViT một lần duy nhất (torch)."""
    global _extractor
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if _extractor is None:
        # Nạp thành phần cần dùng: ViTExtractor.
        from app.core.vit_model import ViTExtractor

        # Gán giá trị cho _extractor.
        _extractor = ViTExtractor()
    # Trả kết quả cho nơi gọi hàm.
    return _extractor


# Định nghĩa hàm get_vectors và các bước xử lý của hàm.
def get_vectors():
    """Nạp vectors_database.json hoặc metadata từ trained_classifier.npz."""
    global _vectors
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if _vectors is None:
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if not VECTORS_PATH.exists():
            # Báo lỗi để nơi gọi xử lý.
            raise FileNotFoundError(f"Khong tim thay vector DB: {VECTORS_PATH}")
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with open(VECTORS_PATH, encoding="utf-8") as f:
            # Gán giá trị cho _vectors.
            _vectors = json.load(f)
    # Trả kết quả cho nơi gọi hàm.
    return _vectors


# Định nghĩa hàm get_trained_index và các bước xử lý của hàm.
def get_trained_index() -> dict[str, Any] | None:
    """Nạp mô hình đã huấn luyện (trained_classifier.npz) vào RAM để truy vấn siêu tốc bằng ma trận."""
    global _trained_index
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if _trained_index is not None:
        # Trả kết quả cho nơi gọi hàm.
        return _trained_index
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not TRAINED_NPZ_PATH.exists():
        # Trả kết quả cho nơi gọi hàm.
        return None

    # Nạp thành phần cần dùng: numpy.
    import numpy as np

    # Gán giá trị cho data.
    data = np.load(TRAINED_NPZ_PATH, allow_pickle=False)
    # Gán giá trị cho classes.
    classes = [str(c) for c in data["classes"].tolist()]
    # Gán giá trị cho yi.
    yi = data["yi"].astype(np.int32)
    # Gán giá trị cho class_indices.
    class_indices = [np.where(yi == idx)[0] for idx in range(len(classes))]

    # Gán giá trị cho _trained_index.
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
    # Trả kết quả cho nơi gọi hàm.
    return _trained_index


# Định nghĩa hàm _calibrate_confidence và các bước xử lý của hàm.
def _calibrate_confidence(raw_sim: float, margin: float) -> float:
    """Chuẩn hóa điểm tương đồng Cosine của ViT-B/16 (thường nằm trong khoảng 0.45 - 0.80 cho ảnh thật)
    sang thang độ tin cậy trực quan [0.0, 0.99] nhưng vẫn giữ tính phân loại chặt chẽ.
    """
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if raw_sim <= 0.25:
        # Trả kết quả cho nơi gọi hàm.
        return max(0.0, float(raw_sim))
    # Gán giá trị cho boost.
    boost = min(0.20, max(0.0, (raw_sim - 0.36) * 0.45) + max(0.0, margin * 0.75))
    # Gán giá trị cho calibrated.
    calibrated = min(0.99, float(raw_sim + boost))
    # Trả kết quả cho nơi gọi hàm.
    return round(calibrated, 4)


# Định nghĩa hàm _score_vector_with_trained_index và các bước xử lý của hàm.
def _score_vector_with_trained_index(query_vector, idx_data: dict[str, Any], top_n: int = 3) -> list[tuple[str, float]]:
    # Nạp thành phần cần dùng: numpy.
    import numpy as np

    # Gán giá trị cho q.
    q = np.asarray(query_vector, dtype=np.float32).reshape(-1)
    # Gán giá trị cho q_norm_val.
    q_norm_val = float(np.linalg.norm(q))
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if q_norm_val <= 1e-8 or q.shape[0] != idx_data["mean_vec"].shape[0]:
        # Trả kết quả cho nơi gọi hàm.
        return []

    # Gán giá trị cho q_unit.
    q_unit = q / q_norm_val
    # Gán giá trị cho q_white.
    q_white = (q_unit - idx_data["mean_vec"]) / idx_data["std_vec"]
    # Gán giá trị cho q_white_norm.
    q_white_norm = float(np.linalg.norm(q_white))
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if q_white_norm > 1e-8:
        # Gán giá trị cho q_white.
        q_white = q_white / q_white_norm

    # Gán giá trị cho raw_sims.
    raw_sims = idx_data["X_norm"] @ q_unit
    # Gán giá trị cho white_sims.
    white_sims = idx_data["X_whitened"] @ q_white
    # Gán giá trị cho proto_sims.
    proto_sims = idx_data["prototypes"] @ q_white
    # Gán giá trị cho ridge_logits.
    ridge_logits = idx_data["W"].T @ q_white

    # Gán giá trị cho classes.
    classes = idx_data["classes"]
    # Gán giá trị cho class_indices.
    class_indices = idx_data["class_indices"]
    # Gán giá trị cho species_scores.
    species_scores: list[tuple[str, float, float]] = []

    # Duyệt lần lượt các phần tử qua (c_idx, sp_key).
    for c_idx, sp_key in enumerate(classes):
        # Gán giá trị cho rows.
        rows = class_indices[c_idx]
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if rows.size == 0:
            # Chuyển sang lần lặp kế tiếp.
            continue
        # Gán giá trị cho c_raw.
        c_raw = raw_sims[rows]
        # Gán giá trị cho c_white.
        c_white = white_sims[rows]

        # Gán giá trị cho raw_max.
        raw_max = float(np.max(c_raw))
        # Gán giá trị cho white_max.
        white_max = float(np.max(c_white))
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if c_raw.size >= 3:
            # Gán giá trị cho top3_raw.
            top3_raw = float(np.mean(np.partition(c_raw, -3)[-3:]))
        else:
            # Gán giá trị cho top3_raw.
            top3_raw = float(np.mean(c_raw))

        # Gán giá trị cho proto_s.
        proto_s = float(proto_sims[c_idx])
        # Gán giá trị cho ridge_s.
        ridge_s = float(ridge_logits[c_idx])

        # Điểm tổng hợp kết hợp: mẫu gần nhất (raw & whitened) + trung bình Top-3 kNN + Prototype + Ridge
        combined = (
            0.62 * raw_max
            + 0.16 * white_max
            + 0.12 * top3_raw
            + 0.06 * proto_s
            + 0.04 * ridge_s
        )
        # Gọi species_scores.append để thực hiện bước xử lý.
        species_scores.append((sp_key, combined, raw_max))

    # Gọi species_scores.sort để thực hiện bước xử lý.
    species_scores.sort(key=lambda item: item[1], reverse=True)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not species_scores:
        # Trả kết quả cho nơi gọi hàm.
        return []

    # Gán giá trị cho top1_combined.
    top1_combined = species_scores[0][1]
    # Gán giá trị cho top2_combined.
    top2_combined = species_scores[1][1] if len(species_scores) > 1 else 0.0
    # Gán giá trị cho margin.
    margin = max(0.0, top1_combined - top2_combined)

    # Gán giá trị cho results.
    results: list[tuple[str, float]] = []
    # Duyệt lần lượt các phần tử qua (rank, (sp_key, combined, raw_max)).
    for rank, (sp_key, combined, raw_max) in enumerate(species_scores[:top_n]):
        # Gán giá trị cho rank_margin.
        rank_margin = margin if rank == 0 else 0.0
        # Gán giá trị cho conf.
        conf = _calibrate_confidence(max(raw_max, combined), rank_margin)
        # Gọi results.append để thực hiện bước xử lý.
        results.append((sp_key, conf))
    # Gọi results.sort để thực hiện bước xử lý.
    results.sort(key=lambda pair: pair[1], reverse=True)
    # Trả kết quả cho nơi gọi hàm.
    return results


# Định nghĩa hàm find_top_matches và các bước xử lý của hàm.
def find_top_matches(query_vector, database_vectors=None, top_n: int = 3):
    """Trả về danh sách [(species_key, similarity), ...] giảm dần, tối đa top_n (không trùng lặp loài)."""
    # Nạp thành phần cần dùng: numpy.
    import numpy as np

    # Nếu không truyền database_vectors tùy chỉnh -> ưu tiên bộ phân loại đã huấn luyện
    if database_vectors is None:
        # Gán giá trị cho trained.
        trained = get_trained_index()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if trained is not None:
            # Trả kết quả cho nơi gọi hàm.
            return _score_vector_with_trained_index(query_vector, trained, top_n=top_n)

    # Gán giá trị cho db.
    db = database_vectors if database_vectors is not None else get_vectors()
    # Gán giá trị cho q.
    q = np.array(query_vector, dtype=float)
    # Gán giá trị cho q_norm.
    q_norm = np.linalg.norm(q)
    # Gán giá trị cho best_by_species.
    best_by_species: dict[str, float] = {}
    # Duyệt lần lượt các phần tử qua item.
    for item in db:
        # Gán giá trị cho v.
        v = np.array(item.get("vector", []), dtype=float)
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if v.shape != q.shape or q_norm <= 0:
            # Chuyển sang lần lặp kế tiếp.
            continue
        # Gán giá trị cho v_norm.
        v_norm = np.linalg.norm(v)
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if v_norm <= 0:
            # Chuyển sang lần lặp kế tiếp.
            continue
        # Gán giá trị cho similarity.
        similarity = float(np.dot(q, v) / (q_norm * v_norm))
        # Gán giá trị cho key.
        key = str(item.get("species_id") or item.get("id"))
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if key not in best_by_species or similarity > best_by_species[key]:
            # Gán giá trị cho best_by_species[key].
            best_by_species[key] = similarity
    # Gán giá trị cho scored.
    scored = sorted(best_by_species.items(), key=lambda pair: pair[1], reverse=True)
    # Trả kết quả cho nơi gọi hàm.
    return scored[:top_n]


# Định nghĩa hàm match_image và các bước xử lý của hàm.
def match_image(pil_image, top_n: int = 3):
    """Ảnh PIL -> (best_key, best_score, [{species_key, similarity}, ...]).
    Tự động quét qua các góc nhìn (Multi-View & Viewfinder Orientation Correction)
    để chọn góc có độ tin cậy và độ phân biệt loài cao nhất.
    """
    # Nạp thành phần cần dùng: generate_candidate_views.
    from app.core.vit_model import generate_candidate_views

    # Gán giá trị cho extractor.
    extractor = get_extractor()
    # Gán giá trị cho views.
    views = generate_candidate_views(pil_image)

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if hasattr(extractor, "extract_vectors_batch") and len(views) > 1:
        # Gán giá trị cho vectors.
        vectors = extractor.extract_vectors_batch(views)
    else:
        # Gán giá trị cho vectors.
        vectors = [extractor.extract_vector(pil_image)]

    # Gán giá trị cho best_top.
    best_top: list[tuple[str, float]] = []
    # Gán giá trị cho best_selection_metric.
    best_selection_metric = -999.0

    # Duyệt lần lượt các phần tử qua vec.
    for vec in vectors:
        # Gán giá trị cho top.
        top = find_top_matches(vec, top_n=top_n)
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if not top:
            # Chuyển sang lần lặp kế tiếp.
            continue
        # Gán giá trị cho top1_score.
        top1_score = top[0][1]
        # Gán giá trị cho top2_score.
        top2_score = top[1][1] if len(top) > 1 else 0.0
        # Gán giá trị cho margin.
        margin = top1_score - top2_score
        # Gán giá trị cho metric.
        metric = top1_score + 0.50 * margin
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if metric > best_selection_metric:
            # Gán giá trị cho best_selection_metric.
            best_selection_metric = metric
            # Gán giá trị cho best_top.
            best_top = top

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not best_top:
        # Trả kết quả cho nơi gọi hàm.
        return None, -1.0, []

    # Gán giá trị cho (best_key, best_score).
    best_key, best_score = best_top[0]
    # Gán giá trị cho predictions.
    predictions = [
        {"species_key": key, "similarity": float(score)} for key, score in best_top
    ]
    # Trả kết quả cho nơi gọi hàm.
    return best_key, float(best_score), predictions
