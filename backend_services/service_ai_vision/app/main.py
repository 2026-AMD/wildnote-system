# Microservice Module: main.py (service_ai_vision)
# Entry point FastAPI — truoc day file nay thieu (Dockerfile trỏ app.main:app nhung khong co).
# Port mac dinh: 8002.

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes import admin_feedback, identify, identify_base64, scans
from app.core.matching import get_vectors
from app.core.species_catalog import load_species_catalog, species_details
from app.core.online_provider import is_configured

app = FastAPI(
    title="Wildnote AI Vision Service",
    description="Nhan anh (multipart hoac Base64), trich vector ViT, so khop loai",
    version="1.0.0",
)

# CORS dev: mac dinh mo toan bo de Expo Web/ tunnel chay duoc.
# Khi len production: dat CORS_ORIGINS=https://domain-cua-ban
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(identify.router)
app.include_router(identify_base64.router)
app.include_router(scans.router)
app.include_router(admin_feedback.router)


@app.get("/catalog", tags=["Species Catalog"])
def list_catalog(q: str | None = None, limit: int = 100, offset: int = 0):
    records = load_species_catalog()
    items = []
    for key in sorted(records):
        details = species_details(key) or {}
        if q and q.casefold() not in (key + " " + details.get("name", "")).casefold():
            continue
        items.append(details)
    limit = min(max(limit, 1), 200)
    return {"items": items[offset:offset + limit], "total": len(items), "limit": limit, "offset": offset}


@app.get("/catalog/{species_key}", tags=["Species Catalog"])
def get_catalog_species(species_key: str):
    item = species_details(species_key)
    if item is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Species not found")
    return item


@app.get("/health", tags=["Health"])
def health_check():
    try:
        vector_count = len(get_vectors())
    except Exception:
        vector_count = 0
    return {
        "status": "ok",
        "service": "wildnote-ai-vision",
        "catalogCount": len(load_species_catalog()),
        "onlineIndexAvailable": vector_count > 0 or is_configured(),
        "onlineProviderConfigured": is_configured(),
        "onlineVectorCount": vector_count,
        "offlineClassMapAvailable": False,
    }
