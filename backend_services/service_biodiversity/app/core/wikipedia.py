# wikipedia.py — goi Wikipedia REST API lay tom tat loai (khong can API key)
#
# Luu y (han che da biet):
# - Khong phai loai nao cung co bai tren Wikipedia (dac biet loai co tinh dia phuong).
# - Tom tat tieng Viet thuong thieu, se fallback tieng Anh.
# - Chi su dung boi enrichment script (chay mot lan), KHONG goi truc tiep khi App request
#   -> tranh rate-limit va lam cham API.

from typing import Any

import httpx

_TIMEOUT = 10.0
_SUMMARY_URL = "https://{lang}.wikipedia.org/api/rest_v1/page/summary/{title}"

# Wikimedia bat buoc User-Agent mo ta (neu khong -> 403 theo robot policy).
_HEADERS = {
    "User-Agent": (
        "WildnoteEnrichment/1.0 (student biodiversity project; "
        "https://github.com/2026-AMD/wildnote-system)"
    )
}


def _get(url: str, params: dict | None = None) -> httpx.Response | None:
    """Ham GET rieng de test mock duoc."""
    try:
        return httpx.get(url, params=params, timeout=_TIMEOUT, headers=_HEADERS)
    except httpx.HTTPError:
        return None


def get_summary(name: str, langs: tuple[str, ...] = ("vi", "en")) -> dict[str, Any] | None:
    """Lay tom tat theo ten loai/ten khoa hoc.

    Tra ve {lang, title, extract, url} hoac None neu khong co bai nao.
    Thu tieng Viet truoc, roi tieng Anh.
    """
    title = name.replace(" ", "_").strip("_")
    if not title:
        return None
    for lang in langs:
        resp = _get(_SUMMARY_URL.format(lang=lang, title=title))
        if resp is None or resp.status_code != 200:
            continue
        try:
            data = resp.json()
        except ValueError:
            continue
        extract = (data or {}).get("extract")
        if extract:
            return {
                "lang": lang,
                "title": data.get("title") or title,
                "extract": extract.strip(),
                "url": (data.get("content_urls") or {}).get("desktop", {}).get("page"),
            }
    return None
