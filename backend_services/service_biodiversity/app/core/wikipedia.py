# wikipedia.py — goi Wikipedia REST API lay tom tat loai (khong can API key)
#
# Luu y (han che da biet):
# - Khong phai loai nao cung co bai tren Wikipedia (dac biet loai co tinh dia phuong).
# - Tom tat tieng Viet thuong thieu, se fallback tieng Anh.
# - Chi su dung boi enrichment script (chay mot lan), KHONG goi truc tiep khi App request
#   -> tranh rate-limit va lam cham API.

# Nạp thành phần cần dùng: Any.
from typing import Any

# Nạp thành phần cần dùng: httpx.
import httpx

# Gán giá trị cho _TIMEOUT.
_TIMEOUT = 10.0
# Gán giá trị cho _SUMMARY_URL.
_SUMMARY_URL = "https://{lang}.wikipedia.org/api/rest_v1/page/summary/{title}"

# Wikimedia bat buoc User-Agent mo ta (neu khong -> 403 theo robot policy).
_HEADERS = {
    "User-Agent": (
        "WildnoteEnrichment/1.0 (student biodiversity project; "
        "https://github.com/2026-AMD/wildnote-system)"
    )
}


# Định nghĩa hàm _get và các bước xử lý của hàm.
def _get(url: str, params: dict | None = None) -> httpx.Response | None:
    """Ham GET rieng de test mock duoc."""
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Trả kết quả cho nơi gọi hàm.
        return httpx.get(url, params=params, timeout=_TIMEOUT, headers=_HEADERS)
    except httpx.HTTPError:
        # Trả kết quả cho nơi gọi hàm.
        return None


# Định nghĩa hàm get_summary và các bước xử lý của hàm.
def get_summary(name: str, langs: tuple[str, ...] = ("vi", "en")) -> dict[str, Any] | None:
    """Lay tom tat theo ten loai/ten khoa hoc.

    Tra ve {lang, title, extract, url} hoac None neu khong co bai nao.
    Thu tieng Viet truoc, roi tieng Anh.
    """
    # Gán giá trị cho title.
    title = name.replace(" ", "_").strip("_")
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not title:
        # Trả kết quả cho nơi gọi hàm.
        return None
    # Duyệt lần lượt các phần tử qua lang.
    for lang in langs:
        # Gán giá trị cho resp.
        resp = _get(_SUMMARY_URL.format(lang=lang, title=title))
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if resp is None or resp.status_code != 200:
            # Chuyển sang lần lặp kế tiếp.
            continue
        # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
        try:
            # Gán giá trị cho data.
            data = resp.json()
        except ValueError:
            # Chuyển sang lần lặp kế tiếp.
            continue
        # Gán giá trị cho extract.
        extract = (data or {}).get("extract")
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if extract:
            # Trả kết quả cho nơi gọi hàm.
            return {
                "lang": lang,
                "title": data.get("title") or title,
                "extract": extract.strip(),
                "url": (data.get("content_urls") or {}).get("desktop", {}).get("page"),
            }
    # Trả kết quả cho nơi gọi hàm.
    return None
