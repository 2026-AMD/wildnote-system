# seed_species.py — nap 249 loai tu species_data.json vao biodiversity.species
#
# CHAY BOI: Phuc (kiem soat database). Script idempotent (chay lai khong sao).
# Khong in/ khong doc password ra man hinh.
#
# Cach chay:
#   python scripts/seed_species.py            # su dung DB_* tu env hoac service_auth/.env
#   python scripts/seed_species.py --check    # chi dem so dong trong file, khong ket noi DB

import argparse
import json
import os
import sys
from pathlib import Path

import psycopg

SERVICE_DIR = Path(__file__).resolve().parents[1]  # backend_services/service_biodiversity
REPO_ROOT = SERVICE_DIR.parents[1]
SPECIES_JSON = SERVICE_DIR / "data" / "species_data.json"
AUTH_ENV = REPO_ROOT / "backend_services" / "service_auth" / ".env"


def load_db_env() -> dict:
    """Doc DB_* tu env truoc, neu thieu thi fallback .env cua service_auth (dev)."""
    keys = ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD")
    vals = {k: os.environ.get(k, "") for k in keys}
    if all(vals.values()):
        return vals
    if not AUTH_ENV.exists():
        missing = [k for k, v in vals.items() if not v]
        raise SystemExit(f"Thieu bien DB: {missing}. Khong tim thay {AUTH_ENV}")
    for line in AUTH_ENV.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            if k.strip() in keys and not vals.get(k.strip()):
                vals[k.strip()] = v.strip().strip('"').strip("'")
    still_missing = [k for k, v in vals.items() if not v]
    if still_missing:
        raise SystemExit(f"Thieu bien DB sau khi doc .env: {still_missing}")
    return vals


def map_record(rec: dict) -> tuple:
    return (
        rec["species_id"],          # species_key
        rec.get("ten_loai") or "",  # common_name
        rec.get("color"),           # color_description
        rec.get("location"),        # distribution_description
        rec.get("warning"),         # warning_text
        rec.get("description"),     # description
    )


UPSERT_SQL = """
INSERT INTO biodiversity.species (
    species_key, common_name, color_description,
    distribution_description, warning_text, description
) VALUES (%s, %s, %s, %s, %s, %s)
ON CONFLICT (species_key) DO UPDATE SET
    common_name = EXCLUDED.common_name,
    color_description = EXCLUDED.color_description,
    distribution_description = EXCLUDED.distribution_description,
    warning_text = EXCLUDED.warning_text,
    description = EXCLUDED.description
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed biodiversity.species tu species_data.json")
    parser.add_argument("--check", action="store_true", help="Chi dem record, khong ket noi DB")
    args = parser.parse_args()

    data = json.loads(SPECIES_JSON.read_text(encoding="utf-8"))
    records = [map_record(rec) for rec in data.values()]
    print(f"Doc {len(records)} loai tu {SPECIES_JSON.name}")

    if args.check:
        print("Che do --check: KHONG ket noi DB.")
        return 0

    env = load_db_env()
    dsn = (
        f"host={env['DB_HOST']} port={env['DB_PORT']} dbname={env['DB_NAME']} "
        f"user={env['DB_USER']} password={env['DB_PASSWORD']}"
    )
    with psycopg.connect(dsn, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.executemany(UPSERT_SQL, records)
            print(f"Da upsert {cur.rowcount} dong vao biodiversity.species")
        # conn context = commit tu dong

    with psycopg.connect(dsn, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT count(*) FROM biodiversity.species")
            print("So dong hien tai trong biodiversity.species:", cur.fetchone()[0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
