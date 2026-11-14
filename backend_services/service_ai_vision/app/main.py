# Microservice Module: main.py (service_ai_vision)
# Entry point FastAPI — truoc day file nay thieu (Dockerfile trỏ app.main:app nhung khong co).
# Port mac dinh: 8002.

# Nạp thành phần cần dùng: os.
import os

# Nạp thành phần cần dùng: FastAPI.
from fastapi import FastAPI
# Nạp thành phần cần dùng: CORSMiddleware.
from fastapi.middleware.cors import CORSMiddleware

# Nạp thành phần cần dùng: admin_feedback, identify, identify_base64.
from app.routes import admin_feedback, identify, identify_base64, scans
# Nạp thành phần cần dùng: get_vectors.
from app.core.matching import get_vectors
# Nạp thành phần cần dùng: load_species_catalog, species_details.
from app.core.species_catalog import load_species_catalog, species_details
# Nạp thành phần cần dùng: is_configured.
from app.core.online_provider import is_configured

# Gán giá trị cho app.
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

# Gọi app.include_router để thực hiện bước xử lý.
app.include_router(identify.router)
# Gọi app.include_router để thực hiện bước xử lý.
app.include_router(identify_base64.router)
# Gọi app.include_router để thực hiện bước xử lý.
app.include_router(scans.router)
# Gọi app.include_router để thực hiện bước xử lý.
app.include_router(admin_feedback.router)


@app.get("/catalog", tags=["Species Catalog"])
def list_catalog(q: str | None = None, limit: int = 100, offset: int = 0):
    # Gán giá trị cho records.
    records = load_species_catalog()
    # Gán giá trị cho items.
    items = []
    # Duyệt lần lượt các phần tử qua key.
    for key in sorted(records):
        # Gán giá trị cho details.
        details = species_details(key) or {}
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if q and q.casefold() not in (key + " " + details.get("name", "")).casefold():
            # Chuyển sang lần lặp kế tiếp.
            continue
        # Gọi items.append để thực hiện bước xử lý.
        items.append(details)
    # Gán giá trị cho limit.
    limit = min(max(limit, 1), 200)
    # Trả kết quả cho nơi gọi hàm.
    return {"items": items[offset:offset + limit], "total": len(items), "limit": limit, "offset": offset}


@app.get("/catalog/{species_key}", tags=["Species Catalog"])
def get_catalog_species(species_key: str):
    # Gán giá trị cho item.
    item = species_details(species_key)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if item is None:
        # Nạp thành phần cần dùng: HTTPException.
        from fastapi import HTTPException
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=404, detail="Species not found")
    # Trả kết quả cho nơi gọi hàm.
    return item


@app.get("/health", tags=["Health"])
def health_check():
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho vector_count.
        vector_count = len(get_vectors())
    except Exception:
        # Gán giá trị cho vector_count.
        vector_count = 0
    # Trả kết quả cho nơi gọi hàm.
    return {
        "status": "ok",
        "service": "wildnote-ai-vision",
        "catalogCount": len(load_species_catalog()),
        "onlineIndexAvailable": vector_count > 0 or is_configured(),
        "onlineProviderConfigured": is_configured(),
        "onlineVectorCount": vector_count,
        "offlineClassMapAvailable": False,
    }
