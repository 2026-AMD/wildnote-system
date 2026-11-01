# Microservice Module: main.py (service_community)
# Entry point FastAPI cho cac API mang xa hoi: leaderboard, events, challenges, badges.
# Port mac dinh: 8004 (xem Dockerfile).

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes import admin, feed_events, journal, leaderboard, posts, support, xp

app = FastAPI(
    title="Wildnote Community Service",
    description="Leaderboard, su kien, thu thach, huy hieu, XP/Level cho App",
    version="1.0.0",
)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=False, allow_methods=["*"], allow_headers=["*"])

app.include_router(admin.router)
app.include_router(posts.router)
app.include_router(journal.router)
app.include_router(leaderboard.router)
app.include_router(feed_events.router)
app.include_router(xp.router)
app.include_router(support.router)


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "service": "wildnote-community"}
