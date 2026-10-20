from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db.database import Base, SessionLocal, engine
from app.db import models_user  # Register SQLAlchemy models
from app.routes.auth import (
    admin_router,
    bootstrap_admin,
    ensure_default_roles,
    router as auth_router,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Suitable for local development.
    # Use database migrations for shared/production environments.
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        ensure_default_roles(db)
        db.commit()
        bootstrap_admin(db)

    yield


app = FastAPI(
    title="Wildnote Authentication Service",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(auth_router)
app.include_router(admin_router)


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok"}
