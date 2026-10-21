
from fastapi import FastAPI

from app.routes.auth import router as auth_router


# Khởi tạo FastAPI
app = FastAPI(
    title="Wildnote Authentication Service",
    description="Authentication and RBAC API for Wildnote",
    version="1.0.0"
)


# Đăng ký các API đăng nhập
app.include_router(auth_router)


# API kiểm tra trạng thái service
@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "service": "wildnote-auth"
    }
