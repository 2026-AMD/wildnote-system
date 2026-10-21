
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker


# Thư mục gốc của Auth Service
BASE_DIR = Path(__file__).resolve().parent.parent


# Đọc thông tin kết nối từ file .env
class Settings(BaseSettings):
    db_host: str = "127.0.0.1"
    db_port: int = 5433
    db_name: str = "wildnote"
    db_user: str = "wildnote_dev"
    db_password: str

        # Khóa dùng để ký và xác minh JWT
    jwt_secret_key: str
    
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()


# Tạo địa chỉ kết nối PostgreSQL
DATABASE_URL = URL.create(
    drivername="postgresql+psycopg",
    username=settings.db_user,
    password=settings.db_password,
    host=settings.db_host,
    port=settings.db_port,
    database=settings.db_name,
)


# SQLAlchemy Engine quản lý kết nối
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True
)


# Tạo phiên làm việc với database
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False
)


# Cung cấp database session cho FastAPI
def get_db():
    with SessionLocal() as db:
        yield db
