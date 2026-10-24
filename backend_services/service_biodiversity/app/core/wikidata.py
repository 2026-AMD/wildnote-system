# wikidata.py — lay ten khoa hoc tu ten thuong dan qua Wikidata API (khong can API key)
#
# Dung boi enrichment script khi GBIF match that bai:
#   'Wild boar' -> wbsearchentities -> Q729 -> wbgetclaims P225 -> 'Sus scrofa'
#   -> GBIF match lai voi ten khoa hoc.
# Wikimedia bat buoc User-Agent mo ta (khong co -> 403).

from typing import Any

import httpx

_TIMEOUT = 10.0
_API = "https://www.wikidata.org/w/api.php"
_HEADERS = {
    "User-Agent": (
        "WildnoteEnrichment/1.0 (student biodiversity project; "
        "https://github.com/2026-AMD/wildnote-system)"
    )
}
_TAXON_NAME_PROP = "P225"  # taxon name (ten khoa hoc)


def _get(params: dict[str, Any]) -> httpx.Response | None:
    """Ham GET rieng de test mock duoc."""
    try:
        return httpx.get(
            _API,
            params={**params, "format": "json"},
            timeout=_TIMEOUT,
            headers=_HEADERS,
        )
    except httpx.HTTPError:
        return None


def lookup_scientific_name(query: str) -> str | None:
    """Ten thuong dan/ten cong dong -> ten khoa hoc (P225) tu Wikidata.

    Tra ve None neu khong tim thay entity hoac entity khong phai dong vat/thuc vat.
    """
    if not query or not query.strip():
        return None

    resp = _get(
        {
            "action": "wbsearchentities",
            "search": query.strip(),
            "language": "en",
            "type": "item",
            "limit": 1,
        }
    )
    if resp is None or resp.status_code != 200:
        return None
    try:
        hits = resp.json().get("search", [])
    except ValueError:
        return None
    if not hits:
        return None
    qid = hits[0].get("id")
    if not qid:
        return None

    resp = _get({"action": "wbgetclaims", "entity": qid, "property": _TAXON_NAME_PROP})
    if resp is None or resp.status_code != 200:
        return None
    try:
        claims = resp.json().get("claims", {}).get(_TAXON_NAME_PROP, [])
    except ValueError:
        return None
    if not claims:
        return None
    try:
        name = claims[0]["mainsnak"]["datavalue"]["value"]
    except (KeyError, IndexError, TypeError):
        return None
    if isinstance(name, str) and name.strip():
        return name.strip()
    return None
