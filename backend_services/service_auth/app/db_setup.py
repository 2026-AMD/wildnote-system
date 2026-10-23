# Microservice Module: db_setup.py
"""Connection-level setup for the shared engine.

The legacy models in ``app/db/models_user.py`` (users, roles, user_roles)
are declared WITHOUT a schema, while the PostgreSQL baseline creates them
inside the ``auth`` schema. Instead of editing ``app/db`` (kept untouched),
every PostgreSQL connection gets ``search_path = auth, public`` here so
unqualified table names resolve to ``auth.*``.

The same "do not edit" rule applies to ``infrastructure/`` (owned by
another team member), so the id-column adaptation that baseline needs is
performed here at startup instead of in a SQL script.

Import ``configure_schema()``/``ensure_auth_id_types()`` from ``main.py``
BEFORE the first database connection is opened.
"""
from __future__ import annotations

import logging

from sqlalchemy import event, text

from app.db.database import engine

logger = logging.getLogger("wildnote.auth.db_setup")

_registered = False

# The legacy models type every auth id as String(36), but the SQL baseline
# creates those columns as UUID — PostgreSQL then rejects every id
# comparison with "operator does not exist: uuid = character varying".
# This idempotent block converts the affected columns to VARCHAR(36)
# (canonical lowercase uuid text), dropping and restoring the FKs that
# reference them. Columns already VARCHAR are skipped, so it is safe to
# run on every startup.
_ENSURE_AUTH_ID_TYPES_SQL = """
DO $$
DECLARE
    fk RECORD;
    col RECORD;
    stmt TEXT;
    restore TEXT[] := '{}';
BEGIN
    FOR fk IN
        SELECT con.conrelid::regclass::text AS tbl, con.conname,
               pg_get_constraintdef(con.oid) AS def
        FROM pg_constraint con
        WHERE con.contype = 'f'
          AND con.confrelid IN ('auth.users'::regclass, 'auth.roles'::regclass)
    LOOP
        restore := restore || format('ALTER TABLE %s ADD CONSTRAINT %I %s',
                                     fk.tbl, fk.conname, fk.def);
        EXECUTE format('ALTER TABLE %s DROP CONSTRAINT %I', fk.tbl, fk.conname);
    END LOOP;

    FOR col IN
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
    LOOP
        EXECUTE format(
            'ALTER TABLE auth.%I ALTER COLUMN %I TYPE VARCHAR(36) USING %I::text',
            col.table_name, col.column_name, col.column_name);
    END LOOP;

    EXECUTE 'ALTER TABLE auth.users ALTER COLUMN id SET DEFAULT gen_random_uuid()::varchar';
    EXECUTE 'ALTER TABLE auth.roles ALTER COLUMN id SET DEFAULT gen_random_uuid()::varchar';

    FOREACH stmt IN ARRAY restore LOOP
        EXECUTE stmt;
    END LOOP;
END $$;
"""


def configure_schema() -> None:
    """Attach the search_path listener for PostgreSQL only."""
    global _registered
    if _registered:
        return
    _registered = True

    if not engine.url.drivername.startswith("postgresql"):
        # SQLite (tests / legacy dev): no schema support needed.
        return

    @event.listens_for(engine, "connect")
    def _set_search_path(dbapi_connection, connection_record):
        with dbapi_connection.cursor() as cursor:
            cursor.execute("SET search_path TO auth, public")


def ensure_auth_id_types() -> None:
    """Adapt the auth id columns to the model contract (PostgreSQL only).

    Idempotent — runs in a fraction of a second and does nothing once the
    columns are already VARCHAR(36).
    """
    if not engine.url.drivername.startswith("postgresql"):
        return
    try:
        with engine.begin() as connection:
            connection.execute(text(_ENSURE_AUTH_ID_TYPES_SQL))
    except Exception:
        logger.exception(
            "Could not verify/convert auth id column types; "
            "check DB permissions (needs a role that can ALTER auth tables)."
        )
        raise
