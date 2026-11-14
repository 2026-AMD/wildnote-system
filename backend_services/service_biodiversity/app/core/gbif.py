# gbif.py — goi GBIF API (khong can API key): khop ten loai + lay toa do occurrences
#
# - /species/match: ten loai -> usageKey + ten khoa hoc chuan.
# - /occurrence/search: usageKey -> cac diem co toa do (vi tri phan tan cua loai).
# Chi su dung boi enrichment script (chay mot lan), khong goi realtime khi App request.

# Nạp thành phần cần dùng: re.
import re
# Nạp thành phần cần dùng: datetime.
from datetime import datetime
# Nạp thành phần cần dùng: Any.
from typing import Any

# Nạp thành phần cần dùng: httpx.
import httpx

# Gán giá trị cho _TIMEOUT.
_TIMEOUT = 15.0
# Gán giá trị cho _BASE.
_BASE = "https://api.gbif.org/v1"
# Gán giá trị cho MATCH_URL.
MATCH_URL = f"{_BASE}/species/match"
# Gán giá trị cho OCCURRENCE_URL.
OCCURRENCE_URL = f"{_BASE}/occurrence/search"


# Định nghĩa hàm _normalize_date và các bước xử lý của hàm.
def _normalize_date(raw: Any) -> str | None:
    """GBIF eventDate co the la 'YYYY-MM-DD', 'YYYY-MM', 'YYYY' hoac khoang
    'a/b' — chuan hoa ve DATE (YYYY-MM-DD) hop le cho Postgres, khong thi None.
    """
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not raw or not isinstance(raw, str):
        # Trả kết quả cho nơi gọi hàm.
        return None
    # Gán giá trị cho s.
    s = raw.strip().split("/")[0]
    # Gán giá trị cho m.
    m = re.match(r"^(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?", s)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not m:
        # Trả kết quả cho nơi gọi hàm.
        return None
    # Gán giá trị cho y.
    y = int(m.group(1))
    # Gán giá trị cho mo.
    mo = int(m.group(2) or 1)
    # Gán giá trị cho d.
    d = int(m.group(3) or 1)
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Trả kết quả cho nơi gọi hàm.
        return datetime(y, mo, d).date().isoformat()
    except ValueError:
        # Trả kết quả cho nơi gọi hàm.
        return datetime(y, mo, 1).date().isoformat()


# Định nghĩa hàm _get và các bước xử lý của hàm.
def _get(url: str, params: dict) -> httpx.Response | None:
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Trả kết quả cho nơi gọi hàm.
        return httpx.get(url, params=params, timeout=_TIMEOUT)
    except httpx.HTTPError:
        # Trả kết quả cho nơi gọi hàm.
        return None


# Định nghĩa hàm match_species và các bước xử lý của hàm.
def match_species(name: str) -> dict[str, Any] | None:
    """Khop ten loai voi GBIF. Tra ve {usage_key, scientific_name, confidence} hoac None."""
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not name or not name.strip():
        # Trả kết quả cho nơi gọi hàm.
        return None
    # Gán giá trị cho resp.
    resp = _get(MATCH_URL, {"name": name.strip(), "strict": "false"})
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if resp is None or resp.status_code != 200:
        # Trả kết quả cho nơi gọi hàm.
        return None
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho data.
        data = resp.json()
    except ValueError:
        # Trả kết quả cho nơi gọi hàm.
        return None
    # Gán giá trị cho usage_key.
    usage_key = data.get("usageKey")
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not usage_key or data.get("matchType") == "NONE":
        # Trả kết quả cho nơi gọi hàm.
        return None
    # Trả kết quả cho nơi gọi hàm.
    return {
        "usage_key": int(usage_key),
        "scientific_name": data.get("scientificName"),
        # canonicalName khong co dau thuyet minh (vi du 'Zostera' thay vi 'Zostera L.')
        # -> dung cho Wikipedia lookup
        "canonical_name": data.get("canonicalName") or data.get("scientificName"),
        "confidence": data.get("confidence"),
        "match_type": data.get("matchType"),
    }


# Định nghĩa hàm fetch_occurrences và các bước xử lý của hàm.
def fetch_occurrences(usage_key: int, limit: int = 20) -> list[dict[str, Any]]:
    """Lay cac occurrence co toa do cua mot loai (toi da `limit` diem)."""
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not usage_key:
        # Trả kết quả cho nơi gọi hàm.
        return []
    # Gán giá trị cho resp.
    resp = _get(
        OCCURRENCE_URL,
        {
            "speciesKey": usage_key,
            "hasCoordinate": "true",
            "limit": min(limit, 300),
        },
    )
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if resp is None or resp.status_code != 200:
        # Trả kết quả cho nơi gọi hàm.
        return []
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho results.
        results = resp.json().get("results", [])
    except ValueError:
        # Trả kết quả cho nơi gọi hàm.
        return []

    # Gán giá trị cho points.
    points: list[dict[str, Any]] = []
    # Duyệt lần lượt các phần tử qua r.
    for r in results:
        # Gán giá trị cho lat.
        lat = r.get("decimalLatitude")
        # Gán giá trị cho lon.
        lon = r.get("decimalLongitude")
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if lat is None or lon is None:
            # Chuyển sang lần lặp kế tiếp.
            continue
        # Gọi points.append để thực hiện bước xử lý.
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
    # Trả kết quả cho nơi gọi hàm.
    return points
