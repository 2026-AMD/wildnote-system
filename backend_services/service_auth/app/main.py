# Microservice Module: main.py
# Kết hợp giữa feature/auth-service và origin/main (add/add conflict),
# sau đó rà soát khởi tạo role (không tự tạo role Admin khi khởi động).
# Engine/SessionLocal lấy từ app.database (PostgreSQL qua .env).
# (Lưu ý: app/db/database.py — fallback sqlite của origin/main — đã được XÓA
#  vì không file nào import; xem lịch sử git nếu cần khôi phục.)

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import SessionLocal
from app.db import models_user  # Register SQLAlchemy models  # noqa: F401
from app.routes.auth import (
    admin_router,
    router as auth_router,
    verify_required_roles,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # CHỈ ĐỌC kiểm tra cấu hình RBAC khi khởi động:
    # - KHÔNG create_all -> không tự tạo/thay đổi schema PostgreSQL.
    # - KHÔNG seed role -> dùng infrastructure/postgres/sql/03_seed_rbac_v1_2.sql.
    # - KHÔNG bootstrap_admin -> không tự động cấp quyền Admin cho tài khoản.
    # Thiếu role -> RuntimeError với thông điệp cấu hình rõ ràng.
    with SessionLocal() as db:
        verify_required_roles(db)

    yield


app = FastAPI(
    title="Wildnote Authentication Service",
    description="Authentication and RBAC API for Wildnote",
    version="1.0.0",
    lifespan=lifespan,
)

# Đăng ký các API đăng nhập, user management (origin/main)
app.include_router(auth_router)
app.include_router(admin_router)


# API kiểm tra trạng thái service
@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "service": "wildnote-auth",
    }
