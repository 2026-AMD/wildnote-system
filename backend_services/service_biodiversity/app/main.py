# Microservice Module: main.py (service_biodiversity)
# Entry point FastAPI cho phep tra cuu thong tin loai va toa do phan tan (PostGIS).
# Port mac dinh: 8003 (xem Dockerfile).

# Nạp thành phần cần dùng: FastAPI.
from fastapi import FastAPI
# Nạp thành phần cần dùng: CORSMiddleware.
from fastapi.middleware.cors import CORSMiddleware

# Nạp thành phần cần dùng: admin_mod, observations, species.
from app.routes import admin_mod, observations, species

# Gán giá trị cho app.
app = FastAPI(
    title="Wildnote Biodiversity Service",
    description="Tra cuu thong tin loai + toa do phan tan (GBIF) + nhat ky quan sat",
    version="1.0.0",
)

# Gọi app.add_middleware để thực hiện bước xử lý.
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=False, allow_methods=["*"], allow_headers=["*"])

# Gọi app.include_router để thực hiện bước xử lý.
app.include_router(species.router)
# Gọi app.include_router để thực hiện bước xử lý.
app.include_router(observations.router)
# Gọi app.include_router để thực hiện bước xử lý.
app.include_router(admin_mod.router)
# Gọi app.include_router để thực hiện bước xử lý.
app.include_router(admin_mod.client_router)


@app.get("/health", tags=["Health"])
def health_check():
    # Trả kết quả cho nơi gọi hàm.
    return {"status": "ok", "service": "wildnote-biodiversity"}
