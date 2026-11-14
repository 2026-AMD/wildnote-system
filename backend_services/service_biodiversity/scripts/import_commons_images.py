"""Import a carefully matched Wikimedia Commons photo for species lacking media.

Preview: python scripts/import_commons_images.py --limit 20
Apply:   python scripts/import_commons_images.py --apply

Existing species photos are never replaced. Ambiguous or unlicensed results are
skipped. Run from the service_biodiversity directory with PostgreSQL available.
"""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: argparse.
import argparse
# Nạp thành phần cần dùng: html.
import html
# Nạp thành phần cần dùng: re.
import re
# Nạp thành phần cần dùng: sys.
import sys
# Nạp thành phần cần dùng: time.
import time
# Nạp thành phần cần dùng: HTMLParser.
from html.parser import HTMLParser
# Nạp thành phần cần dùng: Path.
from pathlib import Path
# Nạp thành phần cần dùng: quote, urlparse.
from urllib.parse import quote, urlparse

# Nạp thành phần cần dùng: httpx.
import httpx
# Nạp thành phần cần dùng: psycopg.
import psycopg

# Gọi sys.path.insert để thực hiện bước xử lý.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Nạp thành phần cần dùng: get_dsn.
from app.core.config import get_dsn  # noqa: E402
# Nạp thành phần cần dùng: MAX_IMAGE_BYTES, delete_object, save_species_image.
from app.core.storage import MAX_IMAGE_BYTES, delete_object, save_species_image  # noqa: E402

# Gán giá trị cho COMMONS_API.
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
# Gán giá trị cho USER_AGENT.
USER_AGENT = "WildnoteEducationalProject/1.0 (https://github.com/2026-AMD/wildnote-system)"
# Gán giá trị cho ALLOWED_LICENSES.
ALLOWED_LICENSES = ("CC0", "CC BY ", "CC BY-SA ", "Public domain", "PD-")
# Gán giá trị cho ALLOWED_MIMES.
ALLOWED_MIMES = {"image/jpeg", "image/png", "image/webp"}
# Gán giá trị cho NON_PHOTO_TERMS.
NON_PHOTO_TERMS = re.compile(
    r"\b(book|logo|diagram|map|illustration|drawing|icon|symbol|flag|"
    r"painting|sketch|stamp|poster|cartoon|chart|graph|distribution|"
    r"range|habitat|specimen|herbarium|jaws|skull|teeth|skeleton|eggrolls|recipe|"
    r"cuisine|dish)\b", re.I
)
# Gán giá trị cho BINOMIAL.
BINOMIAL = re.compile(r"^([A-Z][a-z]+ [a-z][a-z-]+)\b")
# These catalogue labels and scientific names disagree. A photo selected by the
# scientific name would illustrate a different species than the admin expects.
UNSAFE_CATALOGUE_KEYS = {
    "blue_swimmer_crab", "indochinese_tiger", "microbat",
    "moss_rose", "peach_blossom",
}
# Gán giá trị cho APPROVED_FILE_TITLES.
APPROVED_FILE_TITLES = {
    "banded_krait": "File:Bungarus fasciatus, Banded krait - Prachantakham District (23937391991).jpg",
    "great_white_shark": "File:White_shark.jpg",
    "whiteleg_shrimp": "File:Penaeus vannamei 01.jpg",
}
# Visual review found these files to be illustrations, an egg, or an object
# unrelated to the animal/plant. Exclude them even though the title matches.
REJECTED_FILE_TITLES = {
    "File:Bungarus fasciatus.jpg",
    "File:Manihot esculenta 001( bw.jpg",
    "File:Carcharodon carcharias Kruger.jpg",
    "File:Nycticorax nycticorax MHNT.jpg",
    "File:Epinephelus morio.jpg",
    "File:Trapa natans.jpg",
    "File:Litopenaeus vannamei Mexico.jpg",
    "File:Thunnus albacares.jpg",
}


# Định nghĩa hàm binomial_name và các bước xử lý của hàm.
def binomial_name(scientific_name: str) -> str | None:
    """Only an identified genus and species is safe for automatic matching."""
    # Gán giá trị cho match.
    match = BINOMIAL.match(scientific_name.strip())
    # Trả kết quả cho nơi gọi hàm.
    return match.group(1) if match else None


# Định nghĩa lớp _PlainText để nhóm dữ liệu và hành vi liên quan.
class _PlainText(HTMLParser):
    # Định nghĩa hàm __init__ và các bước xử lý của hàm.
    def __init__(self) -> None:
        # Gọi super().__init__ để thực hiện bước xử lý.
        super().__init__()
        # Gán giá trị cho self.parts.
        self.parts: list[str] = []

    # Định nghĩa hàm handle_data và các bước xử lý của hàm.
    def handle_data(self, data: str) -> None:
        # Gọi self.parts.append để thực hiện bước xử lý.
        self.parts.append(data)


# Định nghĩa hàm plain_text và các bước xử lý của hàm.
def plain_text(value: str) -> str:
    # Gán giá trị cho parser.
    parser = _PlainText()
    # Gọi parser.feed để thực hiện bước xử lý.
    parser.feed(value)
    # Trả kết quả cho nơi gọi hàm.
    return " ".join(html.unescape("".join(parser.parts)).split())


# Định nghĩa hàm file_matches_taxon và các bước xử lý của hàm.
def file_matches_taxon(title: str, name_to_match: str) -> bool:
    """Require the selected catalogue name at the start of the file name.

    A broad search can return e.g. an insect perched on a lotus. Such a file
    mentions the lotus but is not a reliable representative photo of it.
    """
    # Gán giá trị cho name.
    name = title.removeprefix("File:").replace("_", " ")
    # Trả kết quả cho nơi gọi hàm.
    return bool(re.match(re.escape(name_to_match.strip()) + r"(?:[\s,.(\-]|$)", name, re.I))


# Định nghĩa hàm commons_candidate và các bước xử lý của hàm.
def commons_candidate(client: httpx.Client, name_to_match: str, species_key: str) -> dict | None:
    # Gán giá trị cho approved_title.
    approved_title = APPROVED_FILE_TITLES.get(species_key)
    # Gán giá trị cho params.
    params = {
        "action": "query", "format": "json", "prop": "imageinfo",
        "iiprop": "url|extmetadata|mime", "iiurlwidth": 640,
    }
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if approved_title:
        # Gán giá trị cho params['titles'].
        params["titles"] = approved_title
    else:
        # Gọi params.update để thực hiện bước xử lý.
        params.update({
            "generator": "search", "gsrsearch": f'intitle:"{name_to_match}"',
            "gsrnamespace": 6, "gsrlimit": 20,
        })
    # Gán giá trị cho response.
    response = client.get(
        COMMONS_API,
        params=params,
    )
    # Gọi response.raise_for_status để thực hiện bước xử lý.
    response.raise_for_status()
    # Gán giá trị cho pages.
    pages = response.json().get("query", {}).get("pages", {}).values()
    # Gán giá trị cho candidates.
    candidates = []
    # Duyệt lần lượt các phần tử qua page.
    for page in pages:
        # Gán giá trị cho title.
        title = page.get("title", "")
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if title in REJECTED_FILE_TITLES:
            # Chuyển sang lần lặp kế tiếp.
            continue
        # Gán giá trị cho is_approved.
        is_approved = bool(approved_title) and title.lower().replace(" ", "_") == approved_title.lower().replace(" ", "_")
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if not is_approved and not file_matches_taxon(title, name_to_match):
            # Chuyển sang lần lặp kế tiếp.
            continue
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if NON_PHOTO_TERMS.search(title):
            # Chuyển sang lần lặp kế tiếp.
            continue
        # Gán giá trị cho info.
        info = (page.get("imageinfo") or [{}])[0]
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if info.get("mime") not in ALLOWED_MIMES:
            # Chuyển sang lần lặp kế tiếp.
            continue
        # Gán giá trị cho metadata.
        metadata = info.get("extmetadata") or {}
        # Gán giá trị cho license_name.
        license_name = plain_text(metadata.get("LicenseShortName", {}).get("value", ""))
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if not license_name.startswith(ALLOWED_LICENSES):
            # Chuyển sang lần lặp kế tiếp.
            continue
        # Gán giá trị cho image_url.
        image_url = info.get("thumburl") or info.get("url")
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if urlparse(image_url or "").hostname not in {"thumb.wikimedia.org", "upload.wikimedia.org"}:
            # Chuyển sang lần lặp kế tiếp.
            continue
        # Gán giá trị cho artist.
        artist = plain_text(metadata.get("Artist", {}).get("value", ""))[:255]
        # Gọi candidates.append để thực hiện bước xử lý.
        candidates.append({
            "title": title,
            "image_url": image_url,
            "source_url": "https://commons.wikimedia.org/wiki/" + quote(title.replace(" ", "_")),
            "artist": artist or "Wikimedia Commons contributor",
            "license": license_name[:100],
        })
    # Stable choice makes a dry run and the subsequent apply comparable.
    return sorted(
        candidates,
        key=lambda item: (
            not item["title"].lower().endswith((".jpg", ".jpeg")),
            len(item["title"]),
            item["title"],
        ),
    )[0] if candidates else None


# Định nghĩa hàm download_image và các bước xử lý của hàm.
def download_image(client: httpx.Client, url: str) -> bytes:
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with client.stream("GET", url) as response:
        # Gọi response.raise_for_status để thực hiện bước xử lý.
        response.raise_for_status()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if response.headers.get("content-type", "").split(";", 1)[0] not in ALLOWED_MIMES:
            # Báo lỗi để nơi gọi xử lý.
            raise ValueError("Wikimedia returned a non-image response")
        # Gán giá trị cho chunks.
        chunks: list[bytes] = []
        # Gán giá trị cho size.
        size = 0
        # Duyệt lần lượt các phần tử qua chunk.
        for chunk in response.iter_bytes():
            # Cập nhật giá trị size.
            size += len(chunk)
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if size > MAX_IMAGE_BYTES:
                # Báo lỗi để nơi gọi xử lý.
                raise ValueError("Wikimedia image exceeds 10 MB")
            # Gọi chunks.append để thực hiện bước xử lý.
            chunks.append(chunk)
        # Trả kết quả cho nơi gọi hàm.
        return b"".join(chunks)


# Định nghĩa hàm main và các bước xử lý của hàm.
def main() -> None:
    # Gán giá trị cho parser.
    parser = argparse.ArgumentParser(description=__doc__)
    # Gọi parser.add_argument để thực hiện bước xử lý.
    parser.add_argument("--apply", action="store_true", help="Download and insert images into the catalogue")
    # Gọi parser.add_argument để thực hiện bước xử lý.
    parser.add_argument("--limit", type=int, default=0, help="Process only the first N missing species")
    # Gọi parser.add_argument để thực hiện bước xử lý.
    parser.add_argument("--only", nargs="*", help="Process only these species keys")
    # Gán giá trị cho args.
    args = parser.parse_args()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if args.limit < 0:
        # Gọi parser.error để thực hiện bước xử lý.
        parser.error("--limit must be non-negative")

    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as db:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with db.cursor() as cur:
            # Gọi cur.execute để thực hiện bước xử lý.
            cur.execute(
                """SELECT s.species_key, s.scientific_name
                   FROM biodiversity.species s
                   WHERE s.scientific_name IS NOT NULL
                     AND btrim(s.scientific_name) <> ''
                     AND NOT EXISTS (
                       SELECT 1 FROM biodiversity.species_media m
                       WHERE m.species_key = s.species_key
                     )
                   ORDER BY s.species_key"""
            )
            # Gán giá trị cho species.
            species = cur.fetchall()
    # Gán giá trị cho species.
    species = [
        (key, name) for key, name in species
        if key not in UNSAFE_CATALOGUE_KEYS and binomial_name(name)
        and (not args.only or key in args.only)
    ]
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if args.limit:
        # Gán giá trị cho species.
        species = species[:args.limit]
    # Gọi print để thực hiện bước xử lý.
    print(f"Missing species images to inspect: {len(species)}; mode={'apply' if args.apply else 'preview'}")
    # Gán giá trị cho found.
    found = imported = skipped = failed = 0
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=20, follow_redirects=True) as client:
        # Duyệt lần lượt các phần tử qua (key, scientific_name).
        for key, scientific_name in species:
            # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
            try:
                # Gán giá trị cho name.
                name = binomial_name(scientific_name)
                # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
                assert name is not None
                # Gán giá trị cho candidate.
                candidate = commons_candidate(client, name, key)
                # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
                if candidate is None:
                    # Cập nhật giá trị skipped.
                    skipped += 1
                    # Gọi print để thực hiện bước xử lý.
                    print(f"SKIP {key}: no closely matched, freely licensed image")
                    # Chuyển sang lần lặp kế tiếp.
                    continue
                # Cập nhật giá trị found.
                found += 1
                # Gọi print để thực hiện bước xử lý.
                print(f"MATCH {key}: {candidate['title']} [{candidate['license']}] {candidate['source_url']}")
                # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
                if args.apply:
                    # Gán giá trị cho data.
                    data = download_image(client, candidate["image_url"])
                    # Gán giá trị cho object_key.
                    object_key = save_species_image(key, data)
                    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
                    try:
                        # Mở tài nguyên trong phạm vi được quản lý tự động.
                        with psycopg.connect(get_dsn(), connect_timeout=10) as db, db.cursor() as cur:
                            # Gọi cur.execute để thực hiện bước xử lý.
                            cur.execute(
                                """INSERT INTO biodiversity.species_media
                                   (species_key, object_key, alt_text, photographer, license_name)
                                   SELECT %s, %s, %s, %s, %s
                                   WHERE NOT EXISTS (
                                     SELECT 1 FROM biodiversity.species_media WHERE species_key=%s
                                   ) RETURNING id""",
                                (key, object_key,
                                 f"{name} — Source: {candidate['source_url']}",
                                 candidate["artist"], candidate["license"], key),
                            )
                            # Gán giá trị cho inserted.
                            inserted = cur.fetchone() is not None
                        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
                        if inserted:
                            # Cập nhật giá trị imported.
                            imported += 1
                        else:
                            # Gọi delete_object để thực hiện bước xử lý.
                            delete_object(object_key)
                            # Cập nhật giá trị skipped.
                            skipped += 1
                    except Exception:
                        # Gọi delete_object để thực hiện bước xử lý.
                        delete_object(object_key)
                        # Báo lỗi để nơi gọi xử lý.
                        raise
            except (httpx.HTTPError, ValueError, psycopg.Error) as exc:
                # Cập nhật giá trị failed.
                failed += 1
                # Gọi print để thực hiện bước xử lý.
                print(f"ERROR {key}: {exc}")
            # Gọi time.sleep để thực hiện bước xử lý.
            time.sleep(0.2)
    # Gọi print để thực hiện bước xử lý.
    print(f"Matched: {found}; imported: {imported}; skipped: {skipped}; errors: {failed}")


# Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
if __name__ == "__main__":
    # Gọi main để thực hiện bước xử lý.
    main()
