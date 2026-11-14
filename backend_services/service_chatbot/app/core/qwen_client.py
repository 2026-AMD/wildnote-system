"""OpenRouter chat-completions client; credentials stay on the backend."""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: Any.
from typing import Any

# Nạp thành phần cần dùng: httpx.
import httpx

# Nạp thành phần cần dùng: config.
from app import config


# Định nghĩa lớp OpenRouterError để nhóm dữ liệu và hành vi liên quan.
class OpenRouterError(RuntimeError):
    # Giữ nhánh này mà không thực hiện thao tác.
    pass


# Định nghĩa hàm complete_chat và các bước xử lý của hàm.
async def complete_chat(messages: list[dict[str, str]]) -> tuple[str, str, int | None]:
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not config.OPENROUTER_API_KEY:
        # Báo lỗi để nơi gọi xử lý.
        raise OpenRouterError("OPENROUTER_API_KEY is not configured")

    # Gán giá trị cho payload.
    payload: dict[str, Any] = {
        "model": config.OPENROUTER_MODEL,
        "messages": messages,
        "max_tokens": config.OPENROUTER_MAX_TOKENS,
        "temperature": 0.4,
    }
    # Gán giá trị cho headers.
    headers = {
        "Authorization": f"Bearer {config.OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "X-Title": "Wildnote",
    }
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        async with httpx.AsyncClient(timeout=config.OPENROUTER_TIMEOUT_SECONDS) as client:
            # Gán giá trị cho response.
            response = await client.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json=payload,
            )
            # Gọi response.raise_for_status để thực hiện bước xử lý.
            response.raise_for_status()
            # Gán giá trị cho result.
            result = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise OpenRouterError("OpenRouter request failed") from exc

    # Gán giá trị cho choices.
    choices = result.get("choices")
    # Gán giá trị cho content.
    content = choices[0].get("message", {}).get("content") if choices else None
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if isinstance(content, list):
        # Gán giá trị cho content.
        content = "".join(
            item.get("text", "") for item in content if isinstance(item, dict)
        )
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not isinstance(content, str) or not content.strip():
        # Báo lỗi để nơi gọi xử lý.
        raise OpenRouterError("OpenRouter returned an empty answer")
    # Gán giá trị cho usage.
    usage = result.get("usage") or {}
    # Gán giá trị cho token_count.
    token_count = usage.get("total_tokens")
    # Trả kết quả cho nơi gọi hàm.
    return (
        content.strip(),
        str(result.get("model") or config.OPENROUTER_MODEL),
        int(token_count) if token_count is not None else None,
    )
