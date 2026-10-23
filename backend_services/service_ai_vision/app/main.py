# Microservice Module: main.py (service_ai_vision)
# Entry point FastAPI — truoc day file nay thieu (Dockerfile trỏ app.main:app nhung khong co).
# Port mac dinh: 8002.

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes import identify, identify_base64, scans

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


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "service": "wildnote-ai-vision"}
