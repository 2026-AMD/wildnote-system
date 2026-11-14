# Microservice Module: db_setup.py
"""Read-only PostgreSQL compatibility checks and connection setup.

The auth models use VARCHAR(36) UUID identifiers and the shared SQL baseline
owns the schema. The service role must never alter shared tables at startup.
"""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: logging.
import logging

# Nạp thành phần cần dùng: event, text.
from sqlalchemy import event, text

# Nạp thành phần cần dùng: engine.
from app.db.database import engine

# Gán giá trị cho logger.
logger = logging.getLogger("wildnote.auth.db_setup")
# Gán giá trị cho _registered.
_registered = False

# Gán giá trị cho _AUTH_UUID_COLUMNS_SQL.
_AUTH_UUID_COLUMNS_SQL = text("""
    SELECT table_name, column_name
    FROM information_schema.columns
    WHERE table_schema = 'auth'
      AND data_type = 'uuid'
      AND (table_name, column_name) IN (
          ('users', 'id'),
          ('roles', 'id'),
          ('user_roles', 'user_id'),
          ('user_roles', 'role_id'),
          ('user_roles', 'assigned_by'),
          ('role_permissions', 'role_id'),
          ('oauth_accounts', 'user_id'),
          ('refresh_tokens', 'user_id'),
          ('password_reset_tokens', 'user_id')
      )
    ORDER BY table_name, column_name
""")


# Định nghĩa hàm configure_schema và các bước xử lý của hàm.
def configure_schema() -> None:
    """Attach the search_path listener for PostgreSQL only."""
    global _registered
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if _registered:
        # Trả kết quả cho nơi gọi hàm.
        return
    # Gán giá trị cho _registered.
    _registered = True

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not engine.url.drivername.startswith("postgresql"):
        # Trả kết quả cho nơi gọi hàm.
        return

    @event.listens_for(engine, "connect")
    def _set_search_path(dbapi_connection, connection_record):
        # SET in a normal transaction is rolled back when SQLAlchemy returns
        # the connection to its pool. Persist it outside a transaction.
        previous_autocommit = dbapi_connection.autocommit
        # Gán giá trị cho dbapi_connection.autocommit.
        dbapi_connection.autocommit = True
        # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
        try:
            # Mở tài nguyên trong phạm vi được quản lý tự động.
            with dbapi_connection.cursor() as cursor:
                # Gọi cursor.execute để thực hiện bước xử lý.
                cursor.execute("SET search_path TO auth, public")
        finally:
            # Gán giá trị cho dbapi_connection.autocommit.
            dbapi_connection.autocommit = previous_autocommit


# Định nghĩa hàm ensure_auth_id_types và các bước xử lý của hàm.
def ensure_auth_id_types() -> None:
    """Verify auth ID types without attempting DDL as the app role."""
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not engine.url.drivername.startswith("postgresql"):
        # Trả kết quả cho nơi gọi hàm.
        return
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with engine.connect() as connection:
        # Gán giá trị cho mismatches.
        mismatches = connection.execute(_AUTH_UUID_COLUMNS_SQL).all()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if mismatches:
        # Gán giá trị cho columns.
        columns = ", ".join(f"auth.{table}.{column}" for table, column in mismatches)
        # Báo lỗi để nơi gọi xử lý.
        raise RuntimeError(
            "Auth UUID ID columns need a one-time migration by the database owner "
            f"before starting the service: {columns}"
        )
    # Gọi logger.debug để thực hiện bước xử lý.
    logger.debug("Auth identifier types are compatible with the application models.")
