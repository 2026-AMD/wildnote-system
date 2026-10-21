
# Đang cân nhắc vì database lấy từ service_auth(liên kết với postgresql qua file này) hay lấy thẳng từ postgresql ở model_user.py
#
# TRẠNG THÁI (sau rà soát merge 2026-10-21): KHÔNG file nào import
# module này (source và test đều dùng app/database.py với PostgreSQL
# qua .env). File được GIỮ NGUYÊN để không xóa code origin/main.
# Nếu bật DATABASE_URL mặc định sqlite://, service sẽ trỏ nhầm DB ->
# KHÔNG dùng file này cho môi trường thật; chuyển sang app/database.py.

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./wildnote_auth.db",
)

connect_args = (
    {"check_same_thread": False}
    if DATABASE_URL.startswith("sqlite")
    else {}
)

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


class Base(DeclarativeBase):
    pass


def get_db():
    """Provide one database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
