# Nạp thành phần cần dùng: FastAPI.
from fastapi import FastAPI
# Nạp thành phần cần dùng: CORSMiddleware.
from fastapi.middleware.cors import CORSMiddleware

# Nạp thành phần cần dùng: config.
from app import config
# Nạp thành phần cần dùng: router.
from app.routes.chat import router

# Gán giá trị cho app.
app = FastAPI(
    title="Wildnote Chatbot Service",
    description="Authenticated biodiversity assistant with PostgreSQL history and OpenRouter",
    version="1.0.0",
)
# Gọi app.add_middleware để thực hiện bước xử lý.
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)
# Gọi app.include_router để thực hiện bước xử lý.
app.include_router(router)


@app.get("/health", tags=["Health"])
def health_check():
    # Trả kết quả cho nơi gọi hàm.
    return {"status": "ok", "service": "wildnote-chatbot"}
