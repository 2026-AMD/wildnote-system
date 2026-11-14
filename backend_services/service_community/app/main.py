# Microservice Module: main.py (service_community)
# Entry point FastAPI cho cac API mang xa hoi: leaderboard, events, challenges, badges.
# Port mac dinh: 8004 (xem Dockerfile).

# Nạp thành phần cần dùng: FastAPI.
from fastapi import FastAPI
# Nạp thành phần cần dùng: CORSMiddleware.
from fastapi.middleware.cors import CORSMiddleware

# Nạp thành phần cần dùng: admin, feed_events, journal.
from app.routes import admin, feed_events, journal, leaderboard, posts, support, xp

# Gán giá trị cho app.
app = FastAPI(
    title="Wildnote Community Service",
    description="Leaderboard, su kien, thu thach, huy hieu, XP/Level cho App",
    version="1.0.0",
)

# Gọi app.add_middleware để thực hiện bước xử lý.
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=False, allow_methods=["*"], allow_headers=["*"])

# Gọi app.include_router để thực hiện bước xử lý.
app.include_router(admin.router)
# Gọi app.include_router để thực hiện bước xử lý.
app.include_router(posts.router)
# Gọi app.include_router để thực hiện bước xử lý.
app.include_router(journal.router)
# Gọi app.include_router để thực hiện bước xử lý.
app.include_router(leaderboard.router)
# Gọi app.include_router để thực hiện bước xử lý.
app.include_router(feed_events.router)
# Gọi app.include_router để thực hiện bước xử lý.
app.include_router(xp.router)
# Gọi app.include_router để thực hiện bước xử lý.
app.include_router(support.router)


@app.get("/health", tags=["Health"])
def health_check():
    # Trả kết quả cho nơi gọi hàm.
    return {"status": "ok", "service": "wildnote-community"}
