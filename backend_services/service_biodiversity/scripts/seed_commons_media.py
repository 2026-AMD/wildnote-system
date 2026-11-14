r"""Back up or restore reviewed Commons species images.

Run from service_biodiversity after seeding biodiversity.species:
  .venv\Scripts\python.exe scripts\seed_commons_media.py --export
  .venv\Scripts\python.exe scripts\seed_commons_media.py --check
  .venv\Scripts\python.exe scripts\seed_commons_media.py --apply

The manifest and files in uploads/species must travel together. Existing media
for a species is never replaced by --apply.
"""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: argparse.
import argparse
# Nạp thành phần cần dùng: json.
import json
# Nạp thành phần cần dùng: sys.
import sys
# Nạp thành phần cần dùng: Path.
from pathlib import Path

# Nạp thành phần cần dùng: psycopg.
import psycopg

# Gọi sys.path.insert để thực hiện bước xử lý.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Nạp thành phần cần dùng: get_dsn.
from app.core.config import get_dsn  # noqa: E402
# Nạp thành phần cần dùng: get_path.
from app.core.storage import get_path  # noqa: E402

# Gán giá trị cho MANIFEST.
MANIFEST = Path(__file__).resolve().parents[1] / "data" / "commons_species_media.json"
# Gán giá trị cho SOURCE_MARKER.
SOURCE_MARKER = " — Source: https://commons.wikimedia.org/wiki/"


# Định nghĩa hàm export và các bước xử lý của hàm.
def export() -> None:
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as db:
        # Gán giá trị cho rows.
        rows = db.execute(
            """SELECT species_key, object_key, alt_text, photographer, license_name
               FROM biodiversity.species_media
               WHERE alt_text LIKE %s
               ORDER BY species_key""",
            ("%" + SOURCE_MARKER + "%",),
        ).fetchall()
    # Gán giá trị cho fields.
    fields = ("species_key", "object_key", "alt_text", "photographer", "license_name")
    # Gán giá trị cho data.
    data = [dict(zip(fields, row)) for row in rows]
    # Gọi MANIFEST.write_text để thực hiện bước xử lý.
    MANIFEST.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # Gọi print để thực hiện bước xử lý.
    print(f"Exported {len(data)} Commons images to {MANIFEST}")


# Định nghĩa hàm load_manifest và các bước xử lý của hàm.
def load_manifest() -> list[dict]:
    # Gán giá trị cho data.
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not isinstance(data, list):
        # Báo lỗi để nơi gọi xử lý.
        raise ValueError("Media manifest must be a list")
    # Gán giá trị cho keys.
    keys: set[str] = set()
    # Duyệt lần lượt các phần tử qua item.
    for item in data:
        # Gán giá trị cho key.
        key = item["species_key"]
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if key in keys:
            # Báo lỗi để nơi gọi xử lý.
            raise ValueError(f"Duplicate species in manifest: {key}")
        # Gọi keys.add để thực hiện bước xử lý.
        keys.add(key)
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if SOURCE_MARKER not in item["alt_text"]:
            # Báo lỗi để nơi gọi xử lý.
            raise ValueError(f"Missing Commons source: {key}")
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if not item["photographer"] or not item["license_name"]:
            # Báo lỗi để nơi gọi xử lý.
            raise ValueError(f"Missing attribution: {key}")
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if not get_path(item["object_key"]).is_file():
            # Báo lỗi để nơi gọi xử lý.
            raise FileNotFoundError(f"Missing image file: {item['object_key']}")
    # Trả kết quả cho nơi gọi hàm.
    return data


# Định nghĩa hàm apply và các bước xử lý của hàm.
def apply(data: list[dict]) -> None:
    # Gán giá trị cho inserted.
    inserted = skipped = 0
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as db:
        # Duyệt lần lượt các phần tử qua item.
        for item in data:
            # Gán giá trị cho row.
            row = db.execute(
                """INSERT INTO biodiversity.species_media
                   (species_key, object_key, alt_text, photographer, license_name)
                   SELECT %s, %s, %s, %s, %s
                   WHERE EXISTS (SELECT 1 FROM biodiversity.species WHERE species_key=%s)
                     AND NOT EXISTS (SELECT 1 FROM biodiversity.species_media WHERE species_key=%s)
                   RETURNING id""",
                (item["species_key"], item["object_key"], item["alt_text"],
                 item["photographer"], item["license_name"],
                 item["species_key"], item["species_key"]),
            ).fetchone()
            # Cập nhật giá trị inserted.
            inserted += bool(row)
            # Cập nhật giá trị skipped.
            skipped += not bool(row)
    # Gọi print để thực hiện bước xử lý.
    print(f"Inserted: {inserted}; already present or species missing: {skipped}")


# Định nghĩa hàm main và các bước xử lý của hàm.
def main() -> None:
    # Gán giá trị cho parser.
    parser = argparse.ArgumentParser(description=__doc__)
    # Gán giá trị cho mode.
    mode = parser.add_mutually_exclusive_group(required=True)
    # Gọi mode.add_argument để thực hiện bước xử lý.
    mode.add_argument("--export", action="store_true", help="Write a manifest from the current database")
    # Gọi mode.add_argument để thực hiện bước xử lý.
    mode.add_argument("--check", action="store_true", help="Validate the manifest and image files")
    # Gọi mode.add_argument để thực hiện bước xử lý.
    mode.add_argument("--apply", action="store_true", help="Restore images to an initialized database")
    # Gán giá trị cho args.
    args = parser.parse_args()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if args.export:
        # Gọi export để thực hiện bước xử lý.
        export()
        # Trả kết quả cho nơi gọi hàm.
        return
    # Gán giá trị cho data.
    data = load_manifest()
    # Gọi print để thực hiện bước xử lý.
    print(f"Validated {len(data)} Commons image files")
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if args.apply:
        # Gọi apply để thực hiện bước xử lý.
        apply(data)


# Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
if __name__ == "__main__":
    # Gọi main để thực hiện bước xử lý.
    main()
