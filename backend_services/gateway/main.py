# Gateway: DUY NHAT MOT CONG CONG KHAI (mac dinh 8000) cho toan bo he thong.
# Nhan request tu Mobile App / Admin Web, route theo tien to duong dan toi 5 service
# dang chay noi bo tren 127.0.0.1 (khong mo ra ben ngoai).
# - /auth, /admin/users|roles|permissions|auth|dashboard      -> service_auth
# - /admin/science/*  (dashboard, observations, species...)   -> service_biodiversity (/admin/*)
# - /admin/community/* (dashboard, posts, events, ...)        -> service_community (/admin/*)
# - /identify, /scans, /catalog                               -> service_ai_vision
# - /species, /observations, /species-proposals               -> service_biodiversity
# - /support, /posts, /events, /challenges, /xp, /leaderboard -> service_community
# - /chat, /conversations, /messages                          -> service_chatbot
from __future__ import annotations

import asyncio
import os
from typing import Optional

import httpx
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

SERVICE_URLS = {
    "auth": os.getenv("AUTH_URL", "http://127.0.0.1:8010"),
    "ai": os.getenv("AI_VISION_URL", "http://127.0.0.1:8012"),
    "bio": os.getenv("BIODIVERSITY_URL", "http://127.0.0.1:8013"),
    "community": os.getenv("COMMUNITY_URL", "http://127.0.0.1:8014"),
    "chatbot": os.getenv("CHATBOT_URL", "http://127.0.0.1:8015"),
}

# (tien to cong khai, service dich, tien to thay the; None = giu nguyen duong dan)
ROUTES: list[tuple[str, str, Optional[str]]] = [
    ("/auth", "auth", None),
    ("/admin/auth", "auth", None),
    ("/admin/users", "auth", None),
    ("/admin/roles", "auth", None),
    ("/admin/permissions", "auth", None),
    ("/admin/audit", "auth", None),
    ("/admin/dashboard", "auth", None),
    ("/admin/science", "bio", "/admin"),
    ("/admin/community", "community", "/admin"),
    ("/support", "community", None),
    ("/identify", "ai", None),
    ("/scans", "ai", None),
    ("/admin/ai-feedback", "ai", None),
    ("/catalog", "ai", None),
    ("/species-proposals", "bio", None),
    ("/species", "bio", None),
    ("/stats", "bio", None),
    ("/observations", "bio", None),
    ("/posts", "community", None),
    ("/reports", "community", None),
    ("/events", "community", None),
    ("/challenges", "community", None),
    ("/badges", "community", None),
    ("/leaderboard", "community", None),
    ("/xp", "community", None),
    ("/levels", "community", None),
    ("/journals", "community", None),
    ("/chat", "chatbot", None),
    ("/conversations", "chatbot", None),
    ("/messages", "chatbot", None),
]
# Route dai hon truoc de /species-proposals khong bi /species nuot.
ROUTES_SORTED = sorted(ROUTES, key=lambda item: len(item[0]), reverse=True)

# Header khong dua qua lai (hop-by-hop) — httpx se tinh lai content-length.
DROP_REQUEST_HEADERS = {"host", "content-length", "connection", "accept-encoding", "transfer-encoding"}
DROP_RESPONSE_HEADERS = {"content-length", "content-encoding", "connection", "transfer-encoding"}

PROXY_TIMEOUT_SECONDS = float(os.getenv("GATEWAY_TIMEOUT_SECONDS", "180"))

app = FastAPI(title="Wildnote Gateway", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict:
    """Trang thai cac service noi bo (duoc admin web / SuperDashboard dung)."""
    async def probe(name: str) -> tuple[str, dict]:
        url = f"{SERVICE_URLS[name]}/health"
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                response = await client.get(url)
                is_up = response.is_success
                return name, {"up": is_up, "detail": response.json() if is_up else response.status_code}
        except Exception as exc:  # noqa: BLE001 - can bao loi ket noi cho client
            return name, {"up": False, "detail": str(exc)}

    results = dict(await asyncio.gather(*(probe(name) for name in SERVICE_URLS)))
    return {
        "status": "ok",
        "service": "gateway",
        "services": results,
    }


@app.get("/")
async def root() -> dict:
    return {
        "service": "gateway",
        "message": "Wildnote single-port gateway. Use /health to check upstream services.",
        "routes": {prefix: SERVICE_URLS[service] for prefix, service, _ in ROUTES_SORTED},
    }


@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
async def proxy(path: str, request: Request) -> Response:
    if request.method == "OPTIONS":
        return Response(status_code=204)

    public_path = f"/{path}"
    matched_prefix: Optional[str] = None
    target_service: Optional[str] = None
    rewrite_prefix: Optional[str] = None
    for prefix, service, rewrite in ROUTES_SORTED:
        if public_path == prefix or public_path.startswith(prefix + "/"):
            matched_prefix = prefix
            target_service = service
            rewrite_prefix = rewrite
            break
    if target_service is None:
        return Response(
            content='{"detail":"No upstream service handles this path."}',
            status_code=404,
            media_type="application/json",
        )

    # /admin/science/observations -> /admin/observations (cai la rewrite_prefix)
    upstream_path = public_path
    if rewrite_prefix:
        upstream_path = rewrite_prefix + public_path[len(matched_prefix) :]
    url = SERVICE_URLS[target_service].rstrip("/") + upstream_path

    headers = {
        key: value
        for key, value in request.headers.items()
        if key.lower() not in DROP_REQUEST_HEADERS
    }
    lower_header_keys = {key.lower() for key in headers}
    if "x-forwarded-host" not in lower_header_keys and "host" in request.headers:
        headers["x-forwarded-host"] = request.headers["host"]
    if "x-forwarded-proto" not in lower_header_keys:
        headers["x-forwarded-proto"] = request.url.scheme
    body = await request.body()

    try:
        async with httpx.AsyncClient(timeout=PROXY_TIMEOUT_SECONDS) as client:
            upstream = await client.request(
                method=request.method,
                url=url,
                params=request.query_params.multi_items(),
                headers=headers,
                content=body,
            )
    except httpx.HTTPError as exc:
        return Response(
            content=f'{{"detail":"Upstream service unavailable: {exc}"}}',
            status_code=502,
            media_type="application/json",
        )

    response_headers = {
        key: value
        for key, value in upstream.headers.items()
        if key.lower() not in DROP_RESPONSE_HEADERS
    }
    return Response(status_code=upstream.status_code, content=upstream.content, headers=response_headers)
