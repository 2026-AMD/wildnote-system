r"""Back up or restore reviewed Commons species images.

Run from service_biodiversity after seeding biodiversity.species:
  .venv\Scripts\python.exe scripts\seed_commons_media.py --export
  .venv\Scripts\python.exe scripts\seed_commons_media.py --check
  .venv\Scripts\python.exe scripts\seed_commons_media.py --apply

The manifest and files in uploads/species must travel together. Existing media
for a species is never replaced by --apply.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_dsn  # noqa: E402
from app.core.storage import get_path  # noqa: E402

MANIFEST = Path(__file__).resolve().parents[1] / "data" / "commons_species_media.json"
SOURCE_MARKER = " — Source: https://commons.wikimedia.org/wiki/"


def export() -> None:
    with psycopg.connect(get_dsn(), connect_timeout=10) as db:
        rows = db.execute(
            """SELECT species_key, object_key, alt_text, photographer, license_name
               FROM biodiversity.species_media
               WHERE alt_text LIKE %s
               ORDER BY species_key""",
            ("%" + SOURCE_MARKER + "%",),
        ).fetchall()
    fields = ("species_key", "object_key", "alt_text", "photographer", "license_name")
    data = [dict(zip(fields, row)) for row in rows]
    MANIFEST.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Exported {len(data)} Commons images to {MANIFEST}")


def load_manifest() -> list[dict]:
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("Media manifest must be a list")
    keys: set[str] = set()
    for item in data:
        key = item["species_key"]
        if key in keys:
            raise ValueError(f"Duplicate species in manifest: {key}")
        keys.add(key)
        if SOURCE_MARKER not in item["alt_text"]:
            raise ValueError(f"Missing Commons source: {key}")
        if not item["photographer"] or not item["license_name"]:
            raise ValueError(f"Missing attribution: {key}")
        if not get_path(item["object_key"]).is_file():
            raise FileNotFoundError(f"Missing image file: {item['object_key']}")
    return data


def apply(data: list[dict]) -> None:
    inserted = skipped = 0
    with psycopg.connect(get_dsn(), connect_timeout=10) as db:
        for item in data:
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
            inserted += bool(row)
            skipped += not bool(row)
    print(f"Inserted: {inserted}; already present or species missing: {skipped}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--export", action="store_true", help="Write a manifest from the current database")
    mode.add_argument("--check", action="store_true", help="Validate the manifest and image files")
    mode.add_argument("--apply", action="store_true", help="Restore images to an initialized database")
    args = parser.parse_args()
    if args.export:
        export()
        return
    data = load_manifest()
    print(f"Validated {len(data)} Commons image files")
    if args.apply:
        apply(data)


if __name__ == "__main__":
    main()
