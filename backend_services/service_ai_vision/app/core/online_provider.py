"""Online inference adapter:
1. Custom HTTP provider contract (VISION_PROVIDER_URL)
2. Hybrid Vision LLM Verification via OpenRouter (OPENROUTER_API_KEY + ViT-B/16 candidates)
   with automatic offline fallback to local ViT-B/16 classifier.
"""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: base64.
import base64
# Nạp thành phần cần dùng: io.
import io
# Nạp thành phần cần dùng: json.
import json
# Nạp thành phần cần dùng: re.
import re
# Nạp thành phần cần dùng: Any.
from typing import Any

# Nạp thành phần cần dùng: httpx.
import httpx
# Nạp thành phần cần dùng: config.
from app.core import config
# Nạp thành phần cần dùng: load_species_catalog.
from app.core.species_catalog import load_species_catalog


# Định nghĩa lớp OnlineProviderError để nhóm dữ liệu và hành vi liên quan.
class OnlineProviderError(RuntimeError):
    # Giữ nhánh này mà không thực hiện thao tác.
    pass


# Định nghĩa hàm is_configured và các bước xử lý của hàm.
def is_configured() -> bool:
    # Trả kết quả cho nơi gọi hàm.
    return bool(config.VISION_PROVIDER_URL)


# Định nghĩa hàm is_vlm_configured và các bước xử lý của hàm.
def is_vlm_configured() -> bool:
    # Trả kết quả cho nơi gọi hàm.
    return bool(config.OPENROUTER_API_KEY)


# Định nghĩa hàm identify_remote và các bước xử lý của hàm.
def identify_remote(
    image: bytes, filename: str, content_type: str
) -> tuple[str | None, float, list[dict[str, Any]]]:
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not is_configured():
        # Báo lỗi để nơi gọi xử lý.
        raise OnlineProviderError("Online provider URL is not configured")
    # Gán giá trị cho headers.
    headers = {"Accept": "application/json"}
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if config.VISION_PROVIDER_API_KEY:
        # Gán giá trị cho headers['Authorization'].
        headers["Authorization"] = f"Bearer {config.VISION_PROVIDER_API_KEY}"
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with httpx.Client(timeout=config.VISION_PROVIDER_TIMEOUT_SECONDS) as client:
            # Gán giá trị cho response.
            response = client.post(
                config.VISION_PROVIDER_URL,
                headers=headers,
                files={
                    "file": (
                        filename or "wildnote-image.jpg",
                        image,
                        content_type or "application/octet-stream",
                    )
                },
            )
            # Gọi response.raise_for_status để thực hiện bước xử lý.
            response.raise_for_status()
            # Gán giá trị cho payload.
            payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise OnlineProviderError("Inference provider request failed") from exc
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not isinstance(payload, dict):
        # Báo lỗi để nơi gọi xử lý.
        raise OnlineProviderError("Inference provider response must be a JSON object")
    # Gán giá trị cho predictions.
    predictions = payload.get("predictions") or []
    # Gán giá trị cho normalized.
    normalized: list[dict[str, Any]] = []
    # Duyệt lần lượt các phần tử qua item.
    for item in predictions:
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if not isinstance(item, dict):
            # Chuyển sang lần lặp kế tiếp.
            continue
        # Gán giá trị cho key.
        key = str(item.get("speciesKey") or item.get("species_key") or "")
        # Gán giá trị cho score.
        score = item.get("similarity", item.get("confidence", item.get("score", 0)))
        # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
        try:
            # Gán giá trị cho score.
            score = float(score)
        except (TypeError, ValueError):
            # Chuyển sang lần lặp kế tiếp.
            continue
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if key and -1 <= score <= 1:
            # Gọi normalized.append để thực hiện bước xử lý.
            normalized.append({"species_key": key, "similarity": score})
    # Gán giá trị cho key.
    key = str(payload.get("speciesKey") or payload.get("species_key") or "") or None
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho confidence.
        confidence = float(payload.get("confidence", payload.get("similarity", 0)))
    except (TypeError, ValueError) as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise OnlineProviderError("Inference provider confidence is invalid") from exc
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not key and normalized:
        # Gán giá trị cho best.
        best = max(normalized, key=lambda item: item["similarity"])
        # Gán giá trị cho (key, confidence).
        key, confidence = best["species_key"], best["similarity"]
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if key:
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if key not in load_species_catalog():
            # Báo lỗi để nơi gọi xử lý.
            raise OnlineProviderError(
                "Inference provider returned a species key absent from species_data.json"
            )
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if not normalized:
            # Gán giá trị cho normalized.
            normalized = [{"species_key": key, "similarity": confidence}]
    # Gọi normalized.sort để thực hiện bước xử lý.
    normalized.sort(key=lambda item: item["similarity"], reverse=True)
    # Trả kết quả cho nơi gọi hàm.
    return key, confidence, normalized[:3]


# Định nghĩa hàm _prepare_vlm_jpeg_b64 và các bước xử lý của hàm.
def _prepare_vlm_jpeg_b64(pil_image) -> str:
    """Chuẩn bị ảnh JPEG 512px đã xoay đúng chiều khung ngắm để gửi lên Vision LLM."""
    # Nạp thành phần cần dùng: ImageOps.
    from PIL import ImageOps

    # Gán giá trị cho raw_rgb.
    raw_rgb = pil_image.convert("RGB")
    # Gán giá trị cho (rw, rh).
    rw, rh = raw_rgb.size
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if rw > rh * 1.3:
        # Ảnh cảm biến ngang (4000x1800) chụp khi cầm dọc máy -> cắt khung ngắm & xoay 270 độ
        view = raw_rgb.crop(
            (int(rw * 0.20), int(rh * 0.12), int(rw * 0.65), int(rh * 0.88))
        ).rotate(270, expand=True)
    else:
        # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
        try:
            # Gán giá trị cho view.
            view = ImageOps.exif_transpose(pil_image).convert("RGB")
        except Exception:
            # Gán giá trị cho view.
            view = raw_rgb
        # Gán giá trị cho (vw, vh).
        vw, vh = view.size
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if vh > vw * 1.3:
            # Gán giá trị cho view.
            view = view.crop(
                (int(vw * 0.10), int(vh * 0.18), int(vw * 0.90), int(vh * 0.65))
            )

    # Gọi view.thumbnail để thực hiện bước xử lý.
    view.thumbnail((512, 512))
    # Gán giá trị cho buf.
    buf = io.BytesIO()
    # Gọi view.save để thực hiện bước xử lý.
    view.save(buf, format="JPEG", quality=82)
    # Trả kết quả cho nơi gọi hàm.
    return base64.b64encode(buf.getvalue()).decode("ascii")


# Định nghĩa hàm refine_with_vlm và các bước xử lý của hàm.
def refine_with_vlm(
    pil_image,
    vit_key: str | None,
    vit_confidence: float,
    vit_predictions: list[dict[str, Any]],
    top_n: int = 3,
) -> tuple[str | None, float, list[dict[str, Any]]]:
    """Kết hợp kết quả ViT-B/16 cục bộ với Vision LLM (OpenRouter) khi có kết nối mạng.
    Nếu không có mạng hoặc hết hạn mức API -> tự động trả về kết quả ViT-B/16 cục bộ.
    """
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not is_vlm_configured():
        # Trả kết quả cho nơi gọi hàm.
        return vit_key, vit_confidence, vit_predictions

    # Nếu ảnh quá nhỏ (ví dụ ảnh giả lập 8x8 trong test) thì bỏ qua VLM
    try:
        # Gán giá trị cho (w, h).
        w, h = pil_image.size
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if w < 32 or h < 32:
            # Trả kết quả cho nơi gọi hàm.
            return vit_key, vit_confidence, vit_predictions
    except Exception:
        # Trả kết quả cho nơi gọi hàm.
        return vit_key, vit_confidence, vit_predictions

    # Gán giá trị cho catalog.
    catalog = load_species_catalog()
    # Gán giá trị cho all_keys.
    all_keys = sorted(catalog.keys())
    # Gán giá trị cho vit_cand_desc.
    vit_cand_desc = ", ".join(
        f"{p['species_key']} ({catalog.get(p['species_key'], {}).get('ten_loai', '')}: {p['similarity']:.2f})"
        for p in vit_predictions[:5]
    )

    # Gán giá trị cho prompt.
    prompt = (
        "Identify the biological species (plant, flower, tree, or animal) shown in the image.\n"
        f"Local ViT top candidates: {vit_cand_desc}\n"
        f"Valid catalog keys: {', '.join(all_keys)}\n"
        "Respond ONLY with a compact JSON object: "
        '{"species_key": "<exact key from valid catalog keys or none>", "confidence": 0.95, "runner_up": "<second best key>"}'
    )

    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho b64_img.
        b64_img = _prepare_vlm_jpeg_b64(pil_image)
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with httpx.Client(timeout=8.0) as client:
            # Gán giá trị cho resp.
            resp = client.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {config.OPENROUTER_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": config.OPENROUTER_VISION_MODEL or "openai/gpt-4o-mini",
                    "temperature": 0.0,
                    "max_tokens": 90,
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": prompt},
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:image/jpeg;base64,{b64_img}"
                                    },
                                },
                            ],
                        }
                    ],
                },
            )
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if resp.status_code != 200:
                # Trả kết quả cho nơi gọi hàm.
                return vit_key, vit_confidence, vit_predictions

            # Gán giá trị cho content.
            content = (
                resp.json()
                .get("choices", [{}])[0]
                .get("message", {})
                .get("content", "")
                .strip()
            )
            # Gán giá trị cho match.
            match = re.search(r"\{.*\}", content, re.DOTALL)
            # Gán giá trị cho parsed.
            parsed = json.loads(match.group(0)) if match else {}
            # Gán giá trị cho vlm_key.
            vlm_key = str(parsed.get("species_key") or "").strip()
            # Gán giá trị cho vlm_conf.
            vlm_conf = float(parsed.get("confidence") or 0.92)
            # Gán giá trị cho runner_up.
            runner_up = str(parsed.get("runner_up") or "").strip()
    except Exception:
        # Trả kết quả cho nơi gọi hàm.
        return vit_key, vit_confidence, vit_predictions

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not vlm_key or vlm_key not in catalog:
        # Trả kết quả cho nơi gọi hàm.
        return vit_key, vit_confidence, vit_predictions

    # Nếu VLM đồng ý với kết quả #1 của ViT -> tăng độ tin cậy
    if vlm_key == vit_key:
        # Gán giá trị cho boosted.
        boosted = round(min(0.99, max(vit_confidence, vlm_conf, 0.92)), 4)
        # Gán giá trị cho updated_preds.
        updated_preds = list(vit_predictions)
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if updated_preds:
            # Gán giá trị cho updated_preds[0].
            updated_preds[0] = {"species_key": vlm_key, "similarity": boosted}
        # Trả kết quả cho nơi gọi hàm.
        return vlm_key, boosted, updated_preds[:top_n]

    # Nếu VLM phát hiện loài chính xác hơn (ví dụ phân biệt Hoa Sen 'lotus' và Hoa Ly 'lily' ở góc chụp nghiêng)
    final_conf = round(min(0.98, max(0.88, vlm_conf)), 4)
    # Gán giá trị cho merged.
    merged: list[dict[str, Any]] = [{"species_key": vlm_key, "similarity": final_conf}]
    # Gán giá trị cho seen.
    seen = {vlm_key}

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if runner_up and runner_up in catalog and runner_up not in seen:
        # Gọi merged.append để thực hiện bước xử lý.
        merged.append({"species_key": runner_up, "similarity": round(max(0.55, final_conf - 0.25), 4)})
        # Gọi seen.add để thực hiện bước xử lý.
        seen.add(runner_up)

    # Duyệt lần lượt các phần tử qua p.
    for p in vit_predictions:
        # Gán giá trị cho k.
        k = p["species_key"]
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if k not in seen and k in catalog:
            # Gọi merged.append để thực hiện bước xử lý.
            merged.append({"species_key": k, "similarity": round(min(p["similarity"], final_conf - 0.15), 4)})
            # Gọi seen.add để thực hiện bước xử lý.
            seen.add(k)

    # Trả kết quả cho nơi gọi hàm.
    return vlm_key, final_conf, merged[:top_n]
