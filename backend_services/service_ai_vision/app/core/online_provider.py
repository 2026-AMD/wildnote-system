"""Online inference adapter:
1. Custom HTTP provider contract (VISION_PROVIDER_URL)
2. Hybrid Vision LLM Verification via OpenRouter (OPENROUTER_API_KEY + ViT-B/16 candidates)
   with automatic offline fallback to local ViT-B/16 classifier.
"""
from __future__ import annotations

import base64
import io
import json
import re
from typing import Any

import httpx
from app.core import config
from app.core.species_catalog import load_species_catalog


class OnlineProviderError(RuntimeError):
    pass


def is_configured() -> bool:
    return bool(config.VISION_PROVIDER_URL)


def is_vlm_configured() -> bool:
    return bool(config.OPENROUTER_API_KEY)


def identify_remote(
    image: bytes, filename: str, content_type: str
) -> tuple[str | None, float, list[dict[str, Any]]]:
    if not is_configured():
        raise OnlineProviderError("Online provider URL is not configured")
    headers = {"Accept": "application/json"}
    if config.VISION_PROVIDER_API_KEY:
        headers["Authorization"] = f"Bearer {config.VISION_PROVIDER_API_KEY}"
    try:
        with httpx.Client(timeout=config.VISION_PROVIDER_TIMEOUT_SECONDS) as client:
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
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise OnlineProviderError("Inference provider request failed") from exc
    if not isinstance(payload, dict):
        raise OnlineProviderError("Inference provider response must be a JSON object")
    predictions = payload.get("predictions") or []
    normalized: list[dict[str, Any]] = []
    for item in predictions:
        if not isinstance(item, dict):
            continue
        key = str(item.get("speciesKey") or item.get("species_key") or "")
        score = item.get("similarity", item.get("confidence", item.get("score", 0)))
        try:
            score = float(score)
        except (TypeError, ValueError):
            continue
        if key and -1 <= score <= 1:
            normalized.append({"species_key": key, "similarity": score})
    key = str(payload.get("speciesKey") or payload.get("species_key") or "") or None
    try:
        confidence = float(payload.get("confidence", payload.get("similarity", 0)))
    except (TypeError, ValueError) as exc:
        raise OnlineProviderError("Inference provider confidence is invalid") from exc
    if not key and normalized:
        best = max(normalized, key=lambda item: item["similarity"])
        key, confidence = best["species_key"], best["similarity"]
    if key:
        if key not in load_species_catalog():
            raise OnlineProviderError(
                "Inference provider returned a species key absent from species_data.json"
            )
        if not normalized:
            normalized = [{"species_key": key, "similarity": confidence}]
    normalized.sort(key=lambda item: item["similarity"], reverse=True)
    return key, confidence, normalized[:3]


def _prepare_vlm_jpeg_b64(pil_image) -> str:
    """Chuẩn bị ảnh JPEG 512px đã xoay đúng chiều khung ngắm để gửi lên Vision LLM."""
    from PIL import ImageOps

    raw_rgb = pil_image.convert("RGB")
    rw, rh = raw_rgb.size
    if rw > rh * 1.3:
        # Ảnh cảm biến ngang (4000x1800) chụp khi cầm dọc máy -> cắt khung ngắm & xoay 270 độ
        view = raw_rgb.crop(
            (int(rw * 0.20), int(rh * 0.12), int(rw * 0.65), int(rh * 0.88))
        ).rotate(270, expand=True)
    else:
        try:
            view = ImageOps.exif_transpose(pil_image).convert("RGB")
        except Exception:
            view = raw_rgb
        vw, vh = view.size
        if vh > vw * 1.3:
            view = view.crop(
                (int(vw * 0.10), int(vh * 0.18), int(vw * 0.90), int(vh * 0.65))
            )

    view.thumbnail((512, 512))
    buf = io.BytesIO()
    view.save(buf, format="JPEG", quality=82)
    return base64.b64encode(buf.getvalue()).decode("ascii")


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
    if not is_vlm_configured():
        return vit_key, vit_confidence, vit_predictions

    # Nếu ảnh quá nhỏ (ví dụ ảnh giả lập 8x8 trong test) thì bỏ qua VLM
    try:
        w, h = pil_image.size
        if w < 32 or h < 32:
            return vit_key, vit_confidence, vit_predictions
    except Exception:
        return vit_key, vit_confidence, vit_predictions

    catalog = load_species_catalog()
    all_keys = sorted(catalog.keys())
    vit_cand_desc = ", ".join(
        f"{p['species_key']} ({catalog.get(p['species_key'], {}).get('ten_loai', '')}: {p['similarity']:.2f})"
        for p in vit_predictions[:5]
    )

    prompt = (
        "Identify the biological species (plant, flower, tree, or animal) shown in the image.\n"
        f"Local ViT top candidates: {vit_cand_desc}\n"
        f"Valid catalog keys: {', '.join(all_keys)}\n"
        "Respond ONLY with a compact JSON object: "
        '{"species_key": "<exact key from valid catalog keys or none>", "confidence": 0.95, "runner_up": "<second best key>"}'
    )

    try:
        b64_img = _prepare_vlm_jpeg_b64(pil_image)
        with httpx.Client(timeout=8.0) as client:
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
            if resp.status_code != 200:
                return vit_key, vit_confidence, vit_predictions

            content = (
                resp.json()
                .get("choices", [{}])[0]
                .get("message", {})
                .get("content", "")
                .strip()
            )
            match = re.search(r"\{.*\}", content, re.DOTALL)
            parsed = json.loads(match.group(0)) if match else {}
            vlm_key = str(parsed.get("species_key") or "").strip()
            vlm_conf = float(parsed.get("confidence") or 0.92)
            runner_up = str(parsed.get("runner_up") or "").strip()
    except Exception:
        return vit_key, vit_confidence, vit_predictions

    if not vlm_key or vlm_key not in catalog:
        return vit_key, vit_confidence, vit_predictions

    # Nếu VLM đồng ý với kết quả #1 của ViT -> tăng độ tin cậy
    if vlm_key == vit_key:
        boosted = round(min(0.99, max(vit_confidence, vlm_conf, 0.92)), 4)
        updated_preds = list(vit_predictions)
        if updated_preds:
            updated_preds[0] = {"species_key": vlm_key, "similarity": boosted}
        return vlm_key, boosted, updated_preds[:top_n]

    # Nếu VLM phát hiện loài chính xác hơn (ví dụ phân biệt Hoa Sen 'lotus' và Hoa Ly 'lily' ở góc chụp nghiêng)
    final_conf = round(min(0.98, max(0.88, vlm_conf)), 4)
    merged: list[dict[str, Any]] = [{"species_key": vlm_key, "similarity": final_conf}]
    seen = {vlm_key}

    if runner_up and runner_up in catalog and runner_up not in seen:
        merged.append({"species_key": runner_up, "similarity": round(max(0.55, final_conf - 0.25), 4)})
        seen.add(runner_up)

    for p in vit_predictions:
        k = p["species_key"]
        if k not in seen and k in catalog:
            merged.append({"species_key": k, "similarity": round(min(p["similarity"], final_conf - 0.15), 4)})
            seen.add(k)

    return vlm_key, final_conf, merged[:top_n]
