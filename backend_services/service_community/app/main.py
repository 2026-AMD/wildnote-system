# Microservice Module: main.py (service_community)
# Entry point FastAPI cho cac API mang xa hoi: leaderboard, events, challenges, badges.
# Port mac dinh: 8004 (xem Dockerfile).

from fastapi import FastAPI

from app.routes import feed_events, leaderboard, xp

app = FastAPI(
    title="Wildnote Community Service",
    description="Leaderboard, su kien, thu thach, huy hieu, XP/Level cho App",
    version="1.0.0",
)

app.include_router(leaderboard.router)
app.include_router(feed_events.router)
app.include_router(xp.router)


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "service": "wildnote-community"}
