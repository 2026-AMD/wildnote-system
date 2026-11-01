# enrich_species_external.py — bo sung ten khoa hoc, toa do (GBIF) va tom tat Wikipedia
# cho cac loai da co trong biodiversity.species.
#
# CHAY BOI: Phuc. Script chi GHI vao biodiversity (species, species_occurrences).
# Idempotent: chi loai chua co gbif_usage_key (tru --force), occurrence dedupe boi unique index.
#
# Cach chay (tu thu muc service_biodiversity):
#   python scripts/enrich_species_external.py --limit 10      # enrichment 10 loai thu
#   python scripts/enrich_species_external.py --dry-run        # in ra han dong, khong goi API/ khong ghi
#   python scripts/enrich_species_external.py --force          # enrichment lai ca loai

import argparse
import re
import sys
import time
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # coi app/ la package

from app.core.gbif import fetch_occurrences, match_species           # noqa: E402
from app.core.wikipedia import get_summary                            # noqa: E402
from app.core.wikidata import lookup_scientific_name                  # noqa: E402
from scripts.seed_species import load_db_env                          # noqa: E402

SLEEP_SECONDS = 0.4  # nhe GBIF/ Wikipedia rate-limit

UPDATE_SPECIES_SQL = """
UPDATE biodiversity.species
SET scientific_name = COALESCE(%s, scientific_name),
    gbif_usage_key = COALESCE(%s, gbif_usage_key),
    wikipedia_summary = COALESCE(%s, wikipedia_summary),
    updated_at = now()
WHERE species_key = %s
"""

INSERT_OCCURRENCE_SQL = """
INSERT INTO biodiversity.species_occurrences (
    species_key, source, locality, country_code,
    latitude, longitude, geom, observed_on, source_url
) VALUES (
    %s, 'gbif', %s, %s,
    %s, %s,
    ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography,
    %s, %s
)
ON CONFLICT (species_key, source, latitude, longitude) DO NOTHING
"""


def extract_scientific_hint(common_name: str, description: str | None) -> str:
    """Ten loai thuong nam trong ngoac don trong ten chung, vi du:
    'Crepe myrtle — Tuong vi (Lagerstroemia)' -> 'Lagerstroemia'
    'Aloe vera (Aloe vera L.)' -> 'Aloe vera'
    Ho tro ca 1 chu (chi genus) va 2 chu (genus + species).
    """
    m = re.search(r"\(([A-Z][a-z]+(?:\s+[a-z]+)?)", common_name or "")
    if m:
        return m.group(1).strip()
    return ""


def enrich(cur, conn, limit: int, force: bool, dry_run: bool) -> dict:
    cur.execute(
        """
        SELECT species_key, COALESCE(scientific_name, ''), COALESCE(common_name, ''),
               COALESCE(description, ''), gbif_usage_key
        FROM biodiversity.species
        WHERE (%s OR gbif_usage_key IS NULL)
        ORDER BY species_key
        LIMIT %s
        """,
        (force, limit),
    )
    rows = cur.fetchall()
    stats = {
        "checked": len(rows),
        "matched": 0,
        "rescued_by_wikidata": 0,
        "occurrences": 0,
        "wiki": 0,
        "failed": 0,
    }

    for species_key, scientific_name, common_name, description, existing_key in rows:
        # 1. GBIF match
        hint = scientific_name or extract_scientific_hint(common_name, description)
        # candidate 2: phan truoc dau gach noi " - " hoac em-dash " — "
        head = re.split(r"\s+[—-]\s+", common_name)[0]
        candidates = list(dict.fromkeys(c for c in (hint, head, common_name) if c))
        match = None
        for cand in candidates:
            match = match_species(cand)
            time.sleep(SLEEP_SECONDS)
            if match:
                break

        # Fallback: ten thuong dan -> Wikidata (P225) -> ten khoa hoc -> GBIF lai
        if not match and head:
            sci = lookup_scientific_name(head)
            time.sleep(SLEEP_SECONDS)
            if sci and sci.lower() != head.lower():
                match = match_species(sci)
                time.sleep(SLEEP_SECONDS)
                if match:
                    stats["rescued_by_wikidata"] += 1
                    print(f"[wikidata] {species_key}: {head} -> {sci}")

        if not match:
            stats["failed"] += 1
            print(f"[!] Khong khop GBIF: {species_key}")
            continue
        stats["matched"] += 1

        # 2. Occurrences -> species_occurrences (PostGIS)
        occ_count = 0
        if not dry_run:
            points = fetch_occurrences(match["usage_key"], limit=20)
            time.sleep(SLEEP_SECONDS)
            for p in points:
                cur.execute(
                    INSERT_OCCURRENCE_SQL,
                    (
                        species_key,
                        p["locality"],
                        p["country_code"],
                        p["latitude"],
                        p["longitude"],
                        p["longitude"],
                        p["latitude"],
                        p["observed_on"],
                        p["source_url"],
                    ),
                )
                occ_count += cur.rowcount
            stats["occurrences"] += occ_count

        # 3. Wikipedia summary (vi -> en) — dung canonicalName (khong dau thuyet minh)
        wiki = get_summary(
            match.get("canonical_name") or match["scientific_name"] or hint or head
        )
        time.sleep(SLEEP_SECONDS)

        if dry_run:
            print(
                f"[dry-run] {species_key}: GBIF={match['scientific_name']} "
                f"(key={match['usage_key']}, confidence={match['confidence']}), "
                f"occurrences={len(points) if not dry_run else '?'}, "
                f"wiki={'co' if wiki else 'khong'}"
            )
            continue

        cur.execute(
            UPDATE_SPECIES_SQL,
            (match["scientific_name"], match["usage_key"], wiki["extract"] if wiki else None, species_key),
        )
        if wiki:
            stats["wiki"] += 1
        conn.commit()
        print(
            f"[ok] {species_key}: {match['scientific_name']} | "
            f"+{occ_count} toa do | wiki={'co (' + wiki['lang'] + ')' if wiki else 'khong'}"
        )

    return stats


def main() -> int:
    parser = argparse.ArgumentParser(description="Bo sung GBIF/ Wikipedia cho biodiversity.species")
    parser.add_argument("--limit", type=int, default=20, help="So loai toi da (mac dinh 20)")
    parser.add_argument("--force", action="store_true", help="Enrichment lai ca loai")
    parser.add_argument("--dry-run", action="store_true", help="Khong goi API/ khong ghi DB")
    args = parser.parse_args()

    env = load_db_env()
    dsn = (
        f"host={env['DB_HOST']} port={env['DB_PORT']} dbname={env['DB_NAME']} "
        f"user={env['DB_USER']} password={env['DB_PASSWORD']}"
    )
    with psycopg.connect(dsn, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            stats = enrich(cur, conn, args.limit, args.force, args.dry_run)

    print()
    print("=== Tong ket ===")
    for k, v in stats.items():
        print(f"{k}: {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
