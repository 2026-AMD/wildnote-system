# tests/test_identify_base64.py
# Test endpoint POST /identify/base64 — MOCK toan bo model/DB/ storage.
# Khong goi torch/ PIL that, KHONG ghi database that.

# Nạp thành phần cần dùng: base64.
import base64
# Nạp thành phần cần dùng: uuid.
import uuid
# Nạp thành phần cần dùng: Path.
from pathlib import Path

# Nạp thành phần cần dùng: pytest.
import pytest
# Nạp thành phần cần dùng: TestClient.
from fastapi.testclient import TestClient

# Nạp thành phần cần dùng: sys.
import sys

# Gọi sys.path.insert để thực hiện bước xử lý.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Nạp thành phần cần dùng: app.
from app.main import app  # noqa: E402
# Nạp thành phần cần dùng: identify_base64.
from app.routes import identify_base64 as m  # noqa: E402

# Gán giá trị cho client.
client = TestClient(app)

# Bytes gia lap "anh" (chi can base64 hop le, vi the 8 byte la du)
FAKE_IMAGE_B64 = base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"\x00" * 8).decode()


# Định nghĩa hàm test_identify_base64_success và các bước xử lý của hàm.
def test_identify_base64_success(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "get_vectors", lambda: [{"species_id": "x"}])
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "open_pil_image", lambda data: object())
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(
        m,
        "match_image",
        lambda img, top_n=3: (
            "crepe_myrtle",
            0.91,
            [
                {"species_key": "crepe_myrtle", "similarity": 0.91},
                {"species_key": "orchid", "similarity": 0.55},
            ],
        ),
    )
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m.storage, "save_image", lambda data, **kw: "fake.png")
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(
        m.scans_repo, "record_scan", lambda **kw: uuid.uuid4()
    )

    # Gán giá trị cho resp.
    resp = client.post(
        "/identify/base64", json={"image_base64": FAKE_IMAGE_B64}
    )

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 200
    # Gán giá trị cho body.
    body = resp.json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["matched"] is True
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["species_key"] == "crepe_myrtle"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["confidence"] == pytest.approx(0.91)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert len(body["predictions"]) == 2
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert uuid.UUID(body["scan_id"])  # scan_id la UUID hop le


# Định nghĩa hàm test_identify_base64_low_confidence_not_matched và các bước xử lý của hàm.
def test_identify_base64_low_confidence_not_matched(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "get_vectors", lambda: [{"species_id": "x"}])
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "open_pil_image", lambda data: object())
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(
        m,
        "match_image",
        lambda img, top_n=3: (
            "orchid",
            0.31,
            [{"species_key": "orchid", "similarity": 0.31}],
        ),
    )
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m.storage, "save_image", lambda data, **kw: "fake.png")
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(
        m.scans_repo, "record_scan", lambda **kw: uuid.uuid4()
    )

    # Gán giá trị cho resp.
    resp = client.post(
        "/identify/base64", json={"image_base64": FAKE_IMAGE_B64}
    )

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 200
    # Gán giá trị cho body.
    body = resp.json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["matched"] is False
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["species_key"] is None
    # van luu lich su scan (status no_match) -> co scan_id tra ve
    assert body["scan_id"]


# Định nghĩa hàm test_identify_base64_invalid_base64 và các bước xử lý của hàm.
def test_identify_base64_invalid_base64():
    # Gán giá trị cho resp.
    resp = client.post(
        "/identify/base64", json={"image_base64": "day-la-base64-sai!!!khongphai"}
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 400
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "IMAGE_INVALID" in resp.json()["detail"]


# Định nghĩa hàm test_identify_base64_db_failure_returns_500 và các bước xử lý của hàm.
def test_identify_base64_db_failure_returns_500(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "get_vectors", lambda: [{"species_id": "x"}])
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m, "open_pil_image", lambda data: object())
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(
        m, "match_image", lambda img, top_n=3: ("orchid", 0.9, [])
    )
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m.storage, "save_image", lambda data, **kw: "fake.png")

    # Định nghĩa hàm _boom và các bước xử lý của hàm.
    def _boom(**kw):
        # Báo lỗi để nơi gọi xử lý.
        raise RuntimeError("DB ket noi that bai")

    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(m.scans_repo, "record_scan", _boom)

    # Gán giá trị cho resp.
    resp = client.post(
        "/identify/base64", json={"image_base64": FAKE_IMAGE_B64}
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 500
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "KHONG_LUU_DUOC_SCAN" in resp.json()["detail"]


# Định nghĩa hàm test_decode_base64_accepts_data_uri_prefix và các bước xử lý của hàm.
def test_decode_base64_accepts_data_uri_prefix():
    # Gán giá trị cho data_uri.
    data_uri = "data:image/png;base64," + FAKE_IMAGE_B64
    # Gán giá trị cho decoded.
    decoded = m.decode_base64_image(data_uri)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert decoded.startswith(b"\x89PNG")


# Định nghĩa hàm test_decode_base64_rejects_empty và các bước xử lý của hàm.
def test_decode_base64_rejects_empty():
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with pytest.raises(ValueError):
        # Gọi m.decode_base64_image để thực hiện bước xử lý.
        m.decode_base64_image("")
