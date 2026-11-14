# wikidata.py — lay ten khoa hoc tu ten thuong dan qua Wikidata API (khong can API key)
#
# Dung boi enrichment script khi GBIF match that bai:
#   'Wild boar' -> wbsearchentities -> Q729 -> wbgetclaims P225 -> 'Sus scrofa'
#   -> GBIF match lai voi ten khoa hoc.
# Wikimedia bat buoc User-Agent mo ta (khong co -> 403).

# Nạp thành phần cần dùng: Any.
from typing import Any

# Nạp thành phần cần dùng: httpx.
import httpx

# Gán giá trị cho _TIMEOUT.
_TIMEOUT = 10.0
# Gán giá trị cho _API.
_API = "https://www.wikidata.org/w/api.php"
# Gán giá trị cho _HEADERS.
_HEADERS = {
    "User-Agent": (
        "WildnoteEnrichment/1.0 (student biodiversity project; "
        "https://github.com/2026-AMD/wildnote-system)"
    )
}
# Gán giá trị cho _TAXON_NAME_PROP.
_TAXON_NAME_PROP = "P225"  # taxon name (ten khoa hoc)


# Định nghĩa hàm _get và các bước xử lý của hàm.
def _get(params: dict[str, Any]) -> httpx.Response | None:
    """Ham GET rieng de test mock duoc."""
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Trả kết quả cho nơi gọi hàm.
        return httpx.get(
            _API,
            params={**params, "format": "json"},
            timeout=_TIMEOUT,
            headers=_HEADERS,
        )
    except httpx.HTTPError:
        # Trả kết quả cho nơi gọi hàm.
        return None


# Định nghĩa hàm lookup_scientific_name và các bước xử lý của hàm.
def lookup_scientific_name(query: str) -> str | None:
    """Ten thuong dan/ten cong dong -> ten khoa hoc (P225) tu Wikidata.

    Tra ve None neu khong tim thay entity hoac entity khong phai dong vat/thuc vat.
    """
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not query or not query.strip():
        # Trả kết quả cho nơi gọi hàm.
        return None

    # Gán giá trị cho resp.
    resp = _get(
        {
            "action": "wbsearchentities",
            "search": query.strip(),
            "language": "en",
            "type": "item",
            "limit": 1,
        }
    )
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if resp is None or resp.status_code != 200:
        # Trả kết quả cho nơi gọi hàm.
        return None
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho hits.
        hits = resp.json().get("search", [])
    except ValueError:
        # Trả kết quả cho nơi gọi hàm.
        return None
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not hits:
        # Trả kết quả cho nơi gọi hàm.
        return None
    # Gán giá trị cho qid.
    qid = hits[0].get("id")
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not qid:
        # Trả kết quả cho nơi gọi hàm.
        return None

    # Gán giá trị cho resp.
    resp = _get({"action": "wbgetclaims", "entity": qid, "property": _TAXON_NAME_PROP})
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if resp is None or resp.status_code != 200:
        # Trả kết quả cho nơi gọi hàm.
        return None
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho claims.
        claims = resp.json().get("claims", {}).get(_TAXON_NAME_PROP, [])
    except ValueError:
        # Trả kết quả cho nơi gọi hàm.
        return None
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not claims:
        # Trả kết quả cho nơi gọi hàm.
        return None
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho name.
        name = claims[0]["mainsnak"]["datavalue"]["value"]
    except (KeyError, IndexError, TypeError):
        # Trả kết quả cho nơi gọi hàm.
        return None
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if isinstance(name, str) and name.strip():
        # Trả kết quả cho nơi gọi hàm.
        return name.strip()
    # Trả kết quả cho nơi gọi hàm.
    return None
