"""Import a carefully matched Wikimedia Commons photo for species lacking media.

Preview: python scripts/import_commons_images.py --limit 20
Apply:   python scripts/import_commons_images.py --apply

Existing species photos are never replaced. Ambiguous or unlicensed results are
skipped. Run from the service_biodiversity directory with PostgreSQL available.
"""
from __future__ import annotations

import argparse
import html
import re
import sys
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, urlparse

import httpx
import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_dsn  # noqa: E402
from app.core.storage import MAX_IMAGE_BYTES, delete_object, save_species_image  # noqa: E402

COMMONS_API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "WildnoteEducationalProject/1.0 (https://github.com/2026-AMD/wildnote-system)"
ALLOWED_LICENSES = ("CC0", "CC BY ", "CC BY-SA ", "Public domain", "PD-")
ALLOWED_MIMES = {"image/jpeg", "image/png", "image/webp"}
NON_PHOTO_TERMS = re.compile(
    r"\b(book|logo|diagram|map|illustration|drawing|icon|symbol|flag|"
    r"painting|sketch|stamp|poster|cartoon|chart|graph|distribution|"
    r"range|habitat|specimen|herbarium|jaws|skull|teeth|skeleton|eggrolls|recipe|"
    r"cuisine|dish)\b", re.I
)
BINOMIAL = re.compile(r"^([A-Z][a-z]+ [a-z][a-z-]+)\b")
# These catalogue labels and scientific names disagree. A photo selected by the
# scientific name would illustrate a different species than the admin expects.
UNSAFE_CATALOGUE_KEYS = {
    "blue_swimmer_crab", "indochinese_tiger", "microbat",
    "moss_rose", "peach_blossom",
}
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


def binomial_name(scientific_name: str) -> str | None:
    """Only an identified genus and species is safe for automatic matching."""
    match = BINOMIAL.match(scientific_name.strip())
    return match.group(1) if match else None


class _PlainText(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def plain_text(value: str) -> str:
    parser = _PlainText()
    parser.feed(value)
    return " ".join(html.unescape("".join(parser.parts)).split())


def file_matches_taxon(title: str, name_to_match: str) -> bool:
    """Require the selected catalogue name at the start of the file name.

    A broad search can return e.g. an insect perched on a lotus. Such a file
    mentions the lotus but is not a reliable representative photo of it.
    """
    name = title.removeprefix("File:").replace("_", " ")
    return bool(re.match(re.escape(name_to_match.strip()) + r"(?:[\s,.(\-]|$)", name, re.I))


def commons_candidate(client: httpx.Client, name_to_match: str, species_key: str) -> dict | None:
    approved_title = APPROVED_FILE_TITLES.get(species_key)
    params = {
        "action": "query", "format": "json", "prop": "imageinfo",
        "iiprop": "url|extmetadata|mime", "iiurlwidth": 640,
    }
    if approved_title:
        params["titles"] = approved_title
    else:
        params.update({
            "generator": "search", "gsrsearch": f'intitle:"{name_to_match}"',
            "gsrnamespace": 6, "gsrlimit": 20,
        })
    response = client.get(
        COMMONS_API,
        params=params,
    )
    response.raise_for_status()
    pages = response.json().get("query", {}).get("pages", {}).values()
    candidates = []
    for page in pages:
        title = page.get("title", "")
        if title in REJECTED_FILE_TITLES:
            continue
        is_approved = bool(approved_title) and title.lower().replace(" ", "_") == approved_title.lower().replace(" ", "_")
        if not is_approved and not file_matches_taxon(title, name_to_match):
            continue
        if NON_PHOTO_TERMS.search(title):
            continue
        info = (page.get("imageinfo") or [{}])[0]
        if info.get("mime") not in ALLOWED_MIMES:
            continue
        metadata = info.get("extmetadata") or {}
        license_name = plain_text(metadata.get("LicenseShortName", {}).get("value", ""))
        if not license_name.startswith(ALLOWED_LICENSES):
            continue
        image_url = info.get("thumburl") or info.get("url")
        if urlparse(image_url or "").hostname not in {"thumb.wikimedia.org", "upload.wikimedia.org"}:
            continue
        artist = plain_text(metadata.get("Artist", {}).get("value", ""))[:255]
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


def download_image(client: httpx.Client, url: str) -> bytes:
    with client.stream("GET", url) as response:
        response.raise_for_status()
        if response.headers.get("content-type", "").split(";", 1)[0] not in ALLOWED_MIMES:
            raise ValueError("Wikimedia returned a non-image response")
        chunks: list[bytes] = []
        size = 0
        for chunk in response.iter_bytes():
            size += len(chunk)
            if size > MAX_IMAGE_BYTES:
                raise ValueError("Wikimedia image exceeds 10 MB")
            chunks.append(chunk)
        return b"".join(chunks)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Download and insert images into the catalogue")
    parser.add_argument("--limit", type=int, default=0, help="Process only the first N missing species")
    parser.add_argument("--only", nargs="*", help="Process only these species keys")
    args = parser.parse_args()
    if args.limit < 0:
        parser.error("--limit must be non-negative")

    with psycopg.connect(get_dsn(), connect_timeout=10) as db:
        with db.cursor() as cur:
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
            species = cur.fetchall()
    species = [
        (key, name) for key, name in species
        if key not in UNSAFE_CATALOGUE_KEYS and binomial_name(name)
        and (not args.only or key in args.only)
    ]
    if args.limit:
        species = species[:args.limit]
    print(f"Missing species images to inspect: {len(species)}; mode={'apply' if args.apply else 'preview'}")
    found = imported = skipped = failed = 0
    with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=20, follow_redirects=True) as client:
        for key, scientific_name in species:
            try:
                name = binomial_name(scientific_name)
                assert name is not None
                candidate = commons_candidate(client, name, key)
                if candidate is None:
                    skipped += 1
                    print(f"SKIP {key}: no closely matched, freely licensed image")
                    continue
                found += 1
                print(f"MATCH {key}: {candidate['title']} [{candidate['license']}] {candidate['source_url']}")
                if args.apply:
                    data = download_image(client, candidate["image_url"])
                    object_key = save_species_image(key, data)
                    try:
                        with psycopg.connect(get_dsn(), connect_timeout=10) as db, db.cursor() as cur:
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
                            inserted = cur.fetchone() is not None
                        if inserted:
                            imported += 1
                        else:
                            delete_object(object_key)
                            skipped += 1
                    except Exception:
                        delete_object(object_key)
                        raise
            except (httpx.HTTPError, ValueError, psycopg.Error) as exc:
                failed += 1
                print(f"ERROR {key}: {exc}")
            time.sleep(0.2)
    print(f"Matched: {found}; imported: {imported}; skipped: {skipped}; errors: {failed}")


if __name__ == "__main__":
    main()
