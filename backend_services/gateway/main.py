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

# Nạp thành phần cần dùng: asyncio.
import asyncio
# Nạp thành phần cần dùng: os.
import os
# Nạp thành phần cần dùng: Optional.
from typing import Optional

# Nạp thành phần cần dùng: httpx.
import httpx
# Nạp thành phần cần dùng: FastAPI, Request, Response.
from fastapi import FastAPI, Request, Response
# Nạp thành phần cần dùng: CORSMiddleware.
from fastapi.middleware.cors import CORSMiddleware

# Gán giá trị cho SERVICE_URLS.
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
# Gán giá trị cho DROP_RESPONSE_HEADERS.
DROP_RESPONSE_HEADERS = {"content-length", "content-encoding", "connection", "transfer-encoding"}

# Gán giá trị cho PROXY_TIMEOUT_SECONDS.
PROXY_TIMEOUT_SECONDS = float(os.getenv("GATEWAY_TIMEOUT_SECONDS", "180"))

# Gán giá trị cho app.
app = FastAPI(title="Wildnote Gateway", version="1.0.0")
# Gọi app.add_middleware để thực hiện bước xử lý.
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
    # Định nghĩa hàm probe và các bước xử lý của hàm.
    async def probe(name: str) -> tuple[str, dict]:
        # Gán giá trị cho url.
        url = f"{SERVICE_URLS[name]}/health"
        # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
        try:
            # Mở tài nguyên trong phạm vi được quản lý tự động.
            async with httpx.AsyncClient(timeout=3.0) as client:
                # Gán giá trị cho response.
                response = await client.get(url)
                # Gán giá trị cho is_up.
                is_up = response.is_success
                # Trả kết quả cho nơi gọi hàm.
                return name, {"up": is_up, "detail": response.json() if is_up else response.status_code}
        except Exception as exc:  # noqa: BLE001 - can bao loi ket noi cho client
            # Trả kết quả cho nơi gọi hàm.
            return name, {"up": False, "detail": str(exc)}

    # Gán giá trị cho results.
    results = dict(await asyncio.gather(*(probe(name) for name in SERVICE_URLS)))
    # Trả kết quả cho nơi gọi hàm.
    return {
        "status": "ok",
        "service": "gateway",
        "services": results,
    }


@app.get("/")
async def root() -> dict:
    # Trả kết quả cho nơi gọi hàm.
    return {
        "service": "gateway",
        "message": "Wildnote single-port gateway. Use /health to check upstream services.",
        "routes": {prefix: SERVICE_URLS[service] for prefix, service, _ in ROUTES_SORTED},
    }


@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
async def proxy(path: str, request: Request) -> Response:
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if request.method == "OPTIONS":
        # Trả kết quả cho nơi gọi hàm.
        return Response(status_code=204)

    # Gán giá trị cho public_path.
    public_path = f"/{path}"
    # Gán giá trị cho matched_prefix.
    matched_prefix: Optional[str] = None
    # Gán giá trị cho target_service.
    target_service: Optional[str] = None
    # Gán giá trị cho rewrite_prefix.
    rewrite_prefix: Optional[str] = None
    # Duyệt lần lượt các phần tử qua (prefix, service, rewrite).
    for prefix, service, rewrite in ROUTES_SORTED:
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if public_path == prefix or public_path.startswith(prefix + "/"):
            # Gán giá trị cho matched_prefix.
            matched_prefix = prefix
            # Gán giá trị cho target_service.
            target_service = service
            # Gán giá trị cho rewrite_prefix.
            rewrite_prefix = rewrite
            # Dừng vòng lặp tại đây.
            break
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if target_service is None:
        # Trả kết quả cho nơi gọi hàm.
        return Response(
            content='{"detail":"No upstream service handles this path."}',
            status_code=404,
            media_type="application/json",
        )

    # /admin/science/observations -> /admin/observations (cai la rewrite_prefix)
    upstream_path = public_path
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if rewrite_prefix:
        # Gán giá trị cho upstream_path.
        upstream_path = rewrite_prefix + public_path[len(matched_prefix) :]
    # Gán giá trị cho url.
    url = SERVICE_URLS[target_service].rstrip("/") + upstream_path

    # Gán giá trị cho headers.
    headers = {
        key: value
        for key, value in request.headers.items()
        if key.lower() not in DROP_REQUEST_HEADERS
    }
    # Gán giá trị cho lower_header_keys.
    lower_header_keys = {key.lower() for key in headers}
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if "x-forwarded-host" not in lower_header_keys and "host" in request.headers:
        # Gán giá trị cho headers['x-forwarded-host'].
        headers["x-forwarded-host"] = request.headers["host"]
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if "x-forwarded-proto" not in lower_header_keys:
        # Gán giá trị cho headers['x-forwarded-proto'].
        headers["x-forwarded-proto"] = request.url.scheme
    # Gán giá trị cho body.
    body = await request.body()

    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        async with httpx.AsyncClient(timeout=PROXY_TIMEOUT_SECONDS) as client:
            # Gán giá trị cho upstream.
            upstream = await client.request(
                method=request.method,
                url=url,
                params=request.query_params.multi_items(),
                headers=headers,
                content=body,
            )
    except httpx.HTTPError as exc:
        # Trả kết quả cho nơi gọi hàm.
        return Response(
            content=f'{{"detail":"Upstream service unavailable: {exc}"}}',
            status_code=502,
            media_type="application/json",
        )

    # Gán giá trị cho response_headers.
    response_headers = {
        key: value
        for key, value in upstream.headers.items()
        if key.lower() not in DROP_RESPONSE_HEADERS
    }
    # Trả kết quả cho nơi gọi hàm.
    return Response(status_code=upstream.status_code, content=upstream.content, headers=response_headers)
