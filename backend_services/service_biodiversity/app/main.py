# Microservice Module: main.py (service_biodiversity)
# Entry point FastAPI cho phep tra cuu thong tin loai va toa do phan tan (PostGIS).
# Port mac dinh: 8003 (xem Dockerfile).

from fastapi import FastAPI

from app.routes import observations, species

app = FastAPI(
    title="Wildnote Biodiversity Service",
    description="Tra cuu thong tin loai + toa do phan tan (GBIF) + nhat ky quan sat",
    version="1.0.0",
)

app.include_router(species.router)
app.include_router(observations.router)


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "service": "wildnote-biodiversity"}
