# gbif.py — goi GBIF API (khong can API key): khop ten loai + lay toa do occurrences
#
# - /species/match: ten loai -> usageKey + ten khoa hoc chuan.
# - /occurrence/search: usageKey -> cac diem co toa do (vi tri phan tan cua loai).
# Chi su dung boi enrichment script (chay mot lan), khong goi realtime khi App request.

import re
from datetime import datetime
from typing import Any

import httpx

_TIMEOUT = 15.0
_BASE = "https://api.gbif.org/v1"
MATCH_URL = f"{_BASE}/species/match"
OCCURRENCE_URL = f"{_BASE}/occurrence/search"


def _normalize_date(raw: Any) -> str | None:
    """GBIF eventDate co the la 'YYYY-MM-DD', 'YYYY-MM', 'YYYY' hoac khoang
    'a/b' — chuan hoa ve DATE (YYYY-MM-DD) hop le cho Postgres, khong thi None.
    """
    if not raw or not isinstance(raw, str):
        return None
    s = raw.strip().split("/")[0]
    m = re.match(r"^(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?", s)
    if not m:
        return None
    y = int(m.group(1))
    mo = int(m.group(2) or 1)
    d = int(m.group(3) or 1)
    try:
        return datetime(y, mo, d).date().isoformat()
    except ValueError:
        return datetime(y, mo, 1).date().isoformat()


def _get(url: str, params: dict) -> httpx.Response | None:
    try:
        return httpx.get(url, params=params, timeout=_TIMEOUT)
    except httpx.HTTPError:
        return None


def match_species(name: str) -> dict[str, Any] | None:
    """Khop ten loai voi GBIF. Tra ve {usage_key, scientific_name, confidence} hoac None."""
    if not name or not name.strip():
        return None
    resp = _get(MATCH_URL, {"name": name.strip(), "strict": "false"})
    if resp is None or resp.status_code != 200:
        return None
    try:
        data = resp.json()
    except ValueError:
        return None
    usage_key = data.get("usageKey")
    if not usage_key or data.get("matchType") == "NONE":
        return None
    return {
        "usage_key": int(usage_key),
        "scientific_name": data.get("scientificName"),
        # canonicalName khong co dau thuyet minh (vi du 'Zostera' thay vi 'Zostera L.')
        # -> dung cho Wikipedia lookup
        "canonical_name": data.get("canonicalName") or data.get("scientificName"),
        "confidence": data.get("confidence"),
        "match_type": data.get("matchType"),
    }


def fetch_occurrences(usage_key: int, limit: int = 20) -> list[dict[str, Any]]:
    """Lay cac occurrence co toa do cua mot loai (toi da `limit` diem)."""
    if not usage_key:
        return []
    resp = _get(
        OCCURRENCE_URL,
        {
            "speciesKey": usage_key,
            "hasCoordinate": "true",
            "limit": min(limit, 300),
        },
    )
    if resp is None or resp.status_code != 200:
        return []
    try:
        results = resp.json().get("results", [])
    except ValueError:
        return []

    points: list[dict[str, Any]] = []
    for r in results:
        lat = r.get("decimalLatitude")
        lon = r.get("decimalLongitude")
        if lat is None or lon is None:
            continue
        points.append(
            {
                "latitude": float(lat),
                "longitude": float(lon),
                "locality": r.get("locality") or r.get("verbatimLocality"),
                "country_code": (r.get("countryCode") or "")[:2] or None,
                "observed_on": _normalize_date(r.get("eventDate")),
                "source_url": f"https://www.gbif.org/occurrence/{r.get('key')}",
            }
        )
    return points
