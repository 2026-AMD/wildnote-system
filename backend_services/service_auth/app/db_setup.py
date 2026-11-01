# Microservice Module: db_setup.py
"""Read-only PostgreSQL compatibility checks and connection setup.

The auth models use VARCHAR(36) UUID identifiers and the shared SQL baseline
owns the schema. The service role must never alter shared tables at startup.
"""
from __future__ import annotations

import logging

from sqlalchemy import event, text

from app.db.database import engine

logger = logging.getLogger("wildnote.auth.db_setup")
_registered = False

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


def configure_schema() -> None:
    """Attach the search_path listener for PostgreSQL only."""
    global _registered
    if _registered:
        return
    _registered = True

    if not engine.url.drivername.startswith("postgresql"):
        return

    @event.listens_for(engine, "connect")
    def _set_search_path(dbapi_connection, connection_record):
        # SET in a normal transaction is rolled back when SQLAlchemy returns
        # the connection to its pool. Persist it outside a transaction.
        previous_autocommit = dbapi_connection.autocommit
        dbapi_connection.autocommit = True
        try:
            with dbapi_connection.cursor() as cursor:
                cursor.execute("SET search_path TO auth, public")
        finally:
            dbapi_connection.autocommit = previous_autocommit


def ensure_auth_id_types() -> None:
    """Verify auth ID types without attempting DDL as the app role."""
    if not engine.url.drivername.startswith("postgresql"):
        return
    with engine.connect() as connection:
        mismatches = connection.execute(_AUTH_UUID_COLUMNS_SQL).all()
    if mismatches:
        columns = ", ".join(f"auth.{table}.{column}" for table, column in mismatches)
        raise RuntimeError(
            "Auth UUID ID columns need a one-time migration by the database owner "
            f"before starting the service: {columns}"
        )
    logger.debug("Auth identifier types are compatible with the application models.")
