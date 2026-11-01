"""OpenRouter chat-completions client; credentials stay on the backend."""
from __future__ import annotations

from typing import Any

import httpx

from app import config


class OpenRouterError(RuntimeError):
    pass


async def complete_chat(messages: list[dict[str, str]]) -> tuple[str, str, int | None]:
    if not config.OPENROUTER_API_KEY:
        raise OpenRouterError("OPENROUTER_API_KEY is not configured")

    payload: dict[str, Any] = {
        "model": config.OPENROUTER_MODEL,
        "messages": messages,
        "max_tokens": config.OPENROUTER_MAX_TOKENS,
        "temperature": 0.4,
    }
    headers = {
        "Authorization": f"Bearer {config.OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "X-Title": "Wildnote",
    }
    try:
        async with httpx.AsyncClient(timeout=config.OPENROUTER_TIMEOUT_SECONDS) as client:
            response = await client.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            result = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise OpenRouterError("OpenRouter request failed") from exc

    choices = result.get("choices")
    content = choices[0].get("message", {}).get("content") if choices else None
    if isinstance(content, list):
        content = "".join(
            item.get("text", "") for item in content if isinstance(item, dict)
        )
    if not isinstance(content, str) or not content.strip():
        raise OpenRouterError("OpenRouter returned an empty answer")
    usage = result.get("usage") or {}
    token_count = usage.get("total_tokens")
    return (
        content.strip(),
        str(result.get("model") or config.OPENROUTER_MODEL),
        int(token_count) if token_count is not None else None,
    )
