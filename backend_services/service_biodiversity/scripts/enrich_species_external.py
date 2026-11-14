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

# Nạp thành phần cần dùng: argparse.
import argparse
# Nạp thành phần cần dùng: re.
import re
# Nạp thành phần cần dùng: sys.
import sys
# Nạp thành phần cần dùng: time.
import time
# Nạp thành phần cần dùng: Path.
from pathlib import Path

# Nạp thành phần cần dùng: psycopg.
import psycopg

# Gọi sys.path.insert để thực hiện bước xử lý.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # coi app/ la package

# Nạp thành phần cần dùng: fetch_occurrences, match_species.
from app.core.gbif import fetch_occurrences, match_species           # noqa: E402
# Nạp thành phần cần dùng: get_summary.
from app.core.wikipedia import get_summary                            # noqa: E402
# Nạp thành phần cần dùng: lookup_scientific_name.
from app.core.wikidata import lookup_scientific_name                  # noqa: E402
# Nạp thành phần cần dùng: load_db_env.
from scripts.seed_species import load_db_env                          # noqa: E402

# Gán giá trị cho SLEEP_SECONDS.
SLEEP_SECONDS = 0.4  # nhe GBIF/ Wikipedia rate-limit

# Gán giá trị cho UPDATE_SPECIES_SQL.
UPDATE_SPECIES_SQL = """
UPDATE biodiversity.species
SET scientific_name = COALESCE(%s, scientific_name),
    gbif_usage_key = COALESCE(%s, gbif_usage_key),
    wikipedia_summary = COALESCE(%s, wikipedia_summary),
    updated_at = now()
WHERE species_key = %s
"""

# Gán giá trị cho INSERT_OCCURRENCE_SQL.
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


# Định nghĩa hàm extract_scientific_hint và các bước xử lý của hàm.
def extract_scientific_hint(common_name: str, description: str | None) -> str:
    """Ten loai thuong nam trong ngoac don trong ten chung, vi du:
    'Crepe myrtle — Tuong vi (Lagerstroemia)' -> 'Lagerstroemia'
    'Aloe vera (Aloe vera L.)' -> 'Aloe vera'
    Ho tro ca 1 chu (chi genus) va 2 chu (genus + species).
    """
    # Gán giá trị cho m.
    m = re.search(r"\(([A-Z][a-z]+(?:\s+[a-z]+)?)", common_name or "")
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if m:
        # Trả kết quả cho nơi gọi hàm.
        return m.group(1).strip()
    # Trả kết quả cho nơi gọi hàm.
    return ""


# Định nghĩa hàm enrich và các bước xử lý của hàm.
def enrich(cur, conn, limit: int, force: bool, dry_run: bool) -> dict:
    # Gọi cur.execute để thực hiện bước xử lý.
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
    # Gán giá trị cho rows.
    rows = cur.fetchall()
    # Gán giá trị cho stats.
    stats = {
        "checked": len(rows),
        "matched": 0,
        "rescued_by_wikidata": 0,
        "occurrences": 0,
        "wiki": 0,
        "failed": 0,
    }

    # Duyệt lần lượt các phần tử qua (species_key, scientific_name, common_name, description.
    for species_key, scientific_name, common_name, description, existing_key in rows:
        # 1. GBIF match
        hint = scientific_name or extract_scientific_hint(common_name, description)
        # candidate 2: phan truoc dau gach noi " - " hoac em-dash " — "
        head = re.split(r"\s+[—-]\s+", common_name)[0]
        # Gán giá trị cho candidates.
        candidates = list(dict.fromkeys(c for c in (hint, head, common_name) if c))
        # Gán giá trị cho match.
        match = None
        # Duyệt lần lượt các phần tử qua cand.
        for cand in candidates:
            # Gán giá trị cho match.
            match = match_species(cand)
            # Gọi time.sleep để thực hiện bước xử lý.
            time.sleep(SLEEP_SECONDS)
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if match:
                # Dừng vòng lặp tại đây.
                break

        # Fallback: ten thuong dan -> Wikidata (P225) -> ten khoa hoc -> GBIF lai
        if not match and head:
            # Gán giá trị cho sci.
            sci = lookup_scientific_name(head)
            # Gọi time.sleep để thực hiện bước xử lý.
            time.sleep(SLEEP_SECONDS)
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if sci and sci.lower() != head.lower():
                # Gán giá trị cho match.
                match = match_species(sci)
                # Gọi time.sleep để thực hiện bước xử lý.
                time.sleep(SLEEP_SECONDS)
                # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
                if match:
                    # Cập nhật giá trị stats['rescued_by_wikidata'].
                    stats["rescued_by_wikidata"] += 1
                    # Gọi print để thực hiện bước xử lý.
                    print(f"[wikidata] {species_key}: {head} -> {sci}")

        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if not match:
            # Cập nhật giá trị stats['failed'].
            stats["failed"] += 1
            # Gọi print để thực hiện bước xử lý.
            print(f"[!] Khong khop GBIF: {species_key}")
            # Chuyển sang lần lặp kế tiếp.
            continue
        # Cập nhật giá trị stats['matched'].
        stats["matched"] += 1

        # 2. Occurrences -> species_occurrences (PostGIS)
        occ_count = 0
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if not dry_run:
            # Gán giá trị cho points.
            points = fetch_occurrences(match["usage_key"], limit=20)
            # Gọi time.sleep để thực hiện bước xử lý.
            time.sleep(SLEEP_SECONDS)
            # Duyệt lần lượt các phần tử qua p.
            for p in points:
                # Gọi cur.execute để thực hiện bước xử lý.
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
                # Cập nhật giá trị occ_count.
                occ_count += cur.rowcount
            # Cập nhật giá trị stats['occurrences'].
            stats["occurrences"] += occ_count

        # 3. Wikipedia summary (vi -> en) — dung canonicalName (khong dau thuyet minh)
        wiki = get_summary(
            match.get("canonical_name") or match["scientific_name"] or hint or head
        )
        # Gọi time.sleep để thực hiện bước xử lý.
        time.sleep(SLEEP_SECONDS)

        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if dry_run:
            # Gọi print để thực hiện bước xử lý.
            print(
                f"[dry-run] {species_key}: GBIF={match['scientific_name']} "
                f"(key={match['usage_key']}, confidence={match['confidence']}), "
                f"occurrences={len(points) if not dry_run else '?'}, "
                f"wiki={'co' if wiki else 'khong'}"
            )
            # Chuyển sang lần lặp kế tiếp.
            continue

        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            UPDATE_SPECIES_SQL,
            (match["scientific_name"], match["usage_key"], wiki["extract"] if wiki else None, species_key),
        )
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if wiki:
            # Cập nhật giá trị stats['wiki'].
            stats["wiki"] += 1
        # Gọi conn.commit để thực hiện bước xử lý.
        conn.commit()
        # Gọi print để thực hiện bước xử lý.
        print(
            f"[ok] {species_key}: {match['scientific_name']} | "
            f"+{occ_count} toa do | wiki={'co (' + wiki['lang'] + ')' if wiki else 'khong'}"
        )

    # Trả kết quả cho nơi gọi hàm.
    return stats


# Định nghĩa hàm main và các bước xử lý của hàm.
def main() -> int:
    # Gán giá trị cho parser.
    parser = argparse.ArgumentParser(description="Bo sung GBIF/ Wikipedia cho biodiversity.species")
    # Gọi parser.add_argument để thực hiện bước xử lý.
    parser.add_argument("--limit", type=int, default=20, help="So loai toi da (mac dinh 20)")
    # Gọi parser.add_argument để thực hiện bước xử lý.
    parser.add_argument("--force", action="store_true", help="Enrichment lai ca loai")
    # Gọi parser.add_argument để thực hiện bước xử lý.
    parser.add_argument("--dry-run", action="store_true", help="Khong goi API/ khong ghi DB")
    # Gán giá trị cho args.
    args = parser.parse_args()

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
            # Gán giá trị cho stats.
            stats = enrich(cur, conn, args.limit, args.force, args.dry_run)

    # Gọi print để thực hiện bước xử lý.
    print()
    # Gọi print để thực hiện bước xử lý.
    print("=== Tong ket ===")
    # Duyệt lần lượt các phần tử qua (k, v).
    for k, v in stats.items():
        # Gọi print để thực hiện bước xử lý.
        print(f"{k}: {v}")
    # Trả kết quả cho nơi gọi hàm.
    return 0


# Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
if __name__ == "__main__":
    # Gọi sys.exit để thực hiện bước xử lý.
    sys.exit(main())
