# Wildnote — PostgreSQL Database Setup on Windows (v1.2)

This kit uses the Wildnote draft v1.2 database baseline: **five schemas, 32 tables, 249 sample species records, four RBAC roles**. It is a **developer baseline**, not a production migration and not a verified implementation of all Figma screens.

**Do not run on an existing database with valuable data. Never execute the v1.1-to-v1.2 upgrade script when creating a fresh database.** The SQL scripts from the previous blueprint were reviewed for file counts and order, but **were not tested against a live PostgreSQL instance here**.

## Option A: PostgreSQL + pgAdmin 4 (no Docker required)

1. Install **PostgreSQL 15+** (including pgAdmin 4) if not already installed. Write down the `postgres` account password you choose.
2. Launch pgAdmin 4; expand `Servers → PostgreSQL`. Connect with your local password.
3. Right-click `Databases → Create → Database…`; choose `Database = wildnote`, `Owner = postgres`; save.
4. Select **wildnote** in the tree, then click **Tools → Query Tool**. Confirm the connection is to `wildnote` (NOT `postgres`).
5. In Query Tool, open and execute **one file at a time in this exact order**:
   - `sql/01_create_schema_v1_2.sql`
   - `sql/02_seed_249_species.sql`
   - `sql/03_seed_rbac_v1_2.sql`
   - `sql/04_verify_database.sql`
6. After each file, inspect Messages. If an error occurs, stop and capture the **first full error message** before rerunning anything.
7. In the tree, right-click `wildnote → Schemas → Refresh`; verify `auth`, `ai_vision`, `biodiversity`, `community`, `chatbot`.

Alternative: use `sql/00_create_database_MANUAL.sql` in Query Tool connected to database **postgres**, not `wildnote`; do **not** run if `wildnote` already exists. `CREATE DATABASE` must not be executed inside a `BEGIN/COMMIT` block.

Connection values when using a default local install: `host=localhost`, `port=5432`, `database=wildnote`, `user=postgres`, password is the one you configured locally. In later steps create a dedicated app DB user with least privilege; avoid using the postgres superuser for app runtime.

## Option B: Docker Desktop + Docker Compose (isolated developer DB)

Prerequisite: Docker Desktop running in Linux container mode. Windows usually needs WSL 2 enabled.

Open **PowerShell in this kit's folder** and run:

```powershell
Copy-Item .env.example .env
notepad .env
```

Change `POSTGRES_PASSWORD` to a unique strong local password and save. Keep `.env` off GitHub.

```powershell
docker compose up -d
# Wait until STATUS is healthy
docker compose ps
```

This Compose stack **automatically creates** database `wildnote`. **Do not run** the `00_create_database_MANUAL.sql` file in Docker mode.

Run the four scripts in sequence; Docker mounts `sql/` inside the container:

```powershell
docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1 -f /init-sql/01_create_schema_v1_2.sql'
docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1 -f /init-sql/02_seed_249_species.sql'
docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1 -f /init-sql/03_seed_rbac_v1_2.sql'
docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1 -f /init-sql/04_verify_database.sql'
```

pgAdmin can connect to this Docker database using `host=127.0.0.1`, `port=5433`, `database=wildnote`, `user=wildnote_dev`, and your `.env` password.

The volume persists data across `docker compose down` and `up`. **Do not use `docker compose down -v`** unless you explicitly intend to delete the local database volume.

## Expected verification

| Schema | Tables |
|---|---:|
| auth | 8 |
| biodiversity | 5 |
| ai_vision | 3 |
| community | 13 |
| chatbot | 3 |
| **Total** | **32** |

Second verification query should show `total_tables=32`, `species_count=249`, `roles_count=4`, `prediction_rank_columns=0`. The prediction model stores `similarity_score` but has no `rank` column. Four seeded roles are `customer`, `science_moderator`, `community_manager`, `super_admin`. SQL does not create an admin user automatically.

## Development notes

- `species_key` values such as `crepe_myrtle` intentionally match the AI model's JSON mapping.
- The seed species descriptions include placeholders; these are starter records, not scientifically reviewed content.
- Cross-service UUID and species-key references are logical references, not SQL foreign keys.
- **Do not store passwords in plain text.** Auth service must hash passwords and enforce authorization for privileged endpoints.
- RBAC permissions and Community/Chatbot scope should be approved by the group before production use.
- When development starts, convert this one-time developer schema baseline to per-service Alembic migrations. Do not let multiple services independently create/modify one another's tables.
- PostgreSQL supports separate databases per service for stronger isolation. Five schemas on one PostgreSQL database is an MVP convenience.

## Common errors

- `database "wildnote" does not exist`: create it first (pgAdmin mode), or run Compose and wait for health (Docker mode).
- `permission denied for schema`: run the initial scripts as the schema owner / DB administrator; later configure dedicated per-service roles.
- `relation does not exist`: likely ran seed before schema, or Query Tool is connected to the wrong database.
- `duplicate database`: skip the create-database step, do not delete existing data.
- `port 5432 already in use`: Docker setup uses 5433 on the host by default; if needed change `POSTGRES_HOST_PORT` in `.env` before initialization.
- When a SQL script fails, share the **first error** and your PostgreSQL version, not passwords or the contents of `.env`.
