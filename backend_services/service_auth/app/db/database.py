
# Đang cân nhắc vì database lấy từ service_auth(liên kết với postgresql qua file này) hay lấy thẳng từ postgresql ở model_user.py

# Nạp thành phần cần dùng: os.
import os

# Nạp thành phần cần dùng: create_engine.
from sqlalchemy import create_engine
# Nạp thành phần cần dùng: DeclarativeBase, sessionmaker.
from sqlalchemy.orm import DeclarativeBase, sessionmaker


# Gán giá trị cho DATABASE_URL.
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./wildnote_auth.db",
)

# Gán giá trị cho connect_args.
connect_args = (
    {"check_same_thread": False}
    if DATABASE_URL.startswith("sqlite")
    else {}
)

# Gán giá trị cho engine.
engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
)

# Gán giá trị cho SessionLocal.
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


# Định nghĩa lớp Base để nhóm dữ liệu và hành vi liên quan.
class Base(DeclarativeBase):
    # Giữ nhánh này mà không thực hiện thao tác.
    pass


# Định nghĩa hàm get_db và các bước xử lý của hàm.
def get_db():
    """Provide one database session per request."""
    # Gán giá trị cho db.
    db = SessionLocal()
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Đánh giá biểu thức tại bước này.
        yield db
    finally:
        # Gọi db.close để thực hiện bước xử lý.
        db.close()
