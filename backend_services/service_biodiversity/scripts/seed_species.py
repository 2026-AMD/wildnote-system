# seed_species.py — nap 249 loai tu species_data.json vao biodiversity.species
#
# CHAY BOI: Phuc (kiem soat database). Script idempotent (chay lai khong sao).
# Khong in/ khong doc password ra man hinh.
#
# Cach chay:
#   python scripts/seed_species.py            # su dung DB_* tu env hoac service_auth/.env
#   python scripts/seed_species.py --check    # chi dem so dong trong file, khong ket noi DB

# Nạp thành phần cần dùng: argparse.
import argparse
# Nạp thành phần cần dùng: json.
import json
# Nạp thành phần cần dùng: os.
import os
# Nạp thành phần cần dùng: sys.
import sys
# Nạp thành phần cần dùng: Path.
from pathlib import Path

# Nạp thành phần cần dùng: psycopg.
import psycopg

# Gán giá trị cho SERVICE_DIR.
SERVICE_DIR = Path(__file__).resolve().parents[1]  # backend_services/service_biodiversity
# Gán giá trị cho REPO_ROOT.
REPO_ROOT = SERVICE_DIR.parents[1]
# Gán giá trị cho SPECIES_JSON.
SPECIES_JSON = SERVICE_DIR / "data" / "species_data.json"
# Gán giá trị cho AUTH_ENV.
AUTH_ENV = REPO_ROOT / "backend_services" / "service_auth" / ".env"


# Định nghĩa hàm load_db_env và các bước xử lý của hàm.
def load_db_env() -> dict:
    """Doc DB_* tu env truoc, neu thieu thi fallback .env cua service_auth (dev)."""
    # Gán giá trị cho keys.
    keys = ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD")
    # Gán giá trị cho vals.
    vals = {k: os.environ.get(k, "") for k in keys}
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if all(vals.values()):
        # Trả kết quả cho nơi gọi hàm.
        return vals
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not AUTH_ENV.exists():
        # Gán giá trị cho missing.
        missing = [k for k, v in vals.items() if not v]
        # Báo lỗi để nơi gọi xử lý.
        raise SystemExit(f"Missing DB env vars: {missing}. File not found: {AUTH_ENV}")
    # Duyệt lần lượt các phần tử qua line.
    for line in AUTH_ENV.read_text(encoding="utf-8").splitlines():
        # Gán giá trị cho line.
        line = line.strip()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if line and not line.startswith("#") and "=" in line:
            # Gán giá trị cho (k, v).
            k, v = line.split("=", 1)
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if k.strip() in keys and not vals.get(k.strip()):
                # Gán giá trị cho vals[k.strip()].
                vals[k.strip()] = v.strip().strip('"').strip("'")
    # Gán giá trị cho still_missing.
    still_missing = [k for k, v in vals.items() if not v]
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if still_missing:
        # Báo lỗi để nơi gọi xử lý.
        raise SystemExit(f"Missing DB env vars after reading .env: {still_missing}")
    # Trả kết quả cho nơi gọi hàm.
    return vals


# Định nghĩa hàm map_record và các bước xử lý của hàm.
def map_record(rec: dict) -> tuple:
    # Trả kết quả cho nơi gọi hàm.
    return (
        rec["species_id"],          # species_key
        rec.get("ten_loai") or "",  # common_name
        rec.get("color"),           # color_description
        rec.get("location"),        # distribution_description
        rec.get("warning"),         # warning_text
        rec.get("description"),     # description
    )


# Gán giá trị cho UPSERT_SQL.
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


# Định nghĩa hàm main và các bước xử lý của hàm.
def main() -> int:
    # Gán giá trị cho parser.
    parser = argparse.ArgumentParser(description="Seed biodiversity.species from species_data.json")
    # Gọi parser.add_argument để thực hiện bước xử lý.
    parser.add_argument("--check", action="store_true", help="Count records only without connecting to DB")
    # Gán giá trị cho args.
    args = parser.parse_args()

    # Gán giá trị cho data.
    data = json.loads(SPECIES_JSON.read_text(encoding="utf-8"))
    # Gán giá trị cho records.
    records = [map_record(rec) for rec in data.values()]
    # Gọi print để thực hiện bước xử lý.
    print(f"Loaded {len(records)} species from {SPECIES_JSON.name}")

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if args.check:
        # Gọi print để thực hiện bước xử lý.
        print("Check mode (--check): skipping DB connection.")
        # Trả kết quả cho nơi gọi hàm.
        return 0

    # Gán giá trị cho env.
    env = load_db_env()
    # Gán giá trị cho dsn.
    dsn = (
        f"host={env['DB_HOST']} port={env['DB_PORT']} dbname={env['DB_NAME']} "
        f"user={env['DB_USER']} password={env['DB_PASSWORD']}"
    )
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(dsn, connect_timeout=10) as conn:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with conn.cursor() as cur:
            # Gọi cur.executemany để thực hiện bước xử lý.
            cur.executemany(UPSERT_SQL, records)
            # Gọi print để thực hiện bước xử lý.
            print(f"Upserted {cur.rowcount} rows into biodiversity.species")
        # conn context = commit tu dong

    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(dsn, connect_timeout=10) as conn:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with conn.cursor() as cur:
            # Gọi cur.execute để thực hiện bước xử lý.
            cur.execute("SELECT count(*) FROM biodiversity.species")
            # Gọi print để thực hiện bước xử lý.
            print("Current row count in biodiversity.species:", cur.fetchone()[0])
    # Trả kết quả cho nơi gọi hàm.
    return 0


# Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
if __name__ == "__main__":
    # Gọi sys.exit để thực hiện bước xử lý.
    sys.exit(main())
