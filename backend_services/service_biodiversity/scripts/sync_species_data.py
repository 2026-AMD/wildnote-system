"""Copy the canonical biodiversity catalog to the AI service and mobile app."""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: json.
import json
# Nạp thành phần cần dùng: Path.
from pathlib import Path
# Nạp thành phần cần dùng: shutil.
import shutil

# Gán giá trị cho SERVICE_DIR.
SERVICE_DIR = Path(__file__).resolve().parents[1]
# Gán giá trị cho REPO_ROOT.
REPO_ROOT = SERVICE_DIR.parents[1]
# Gán giá trị cho SOURCE.
SOURCE = SERVICE_DIR / "data" / "species_data.json"
# Gán giá trị cho TARGETS.
TARGETS = (
    REPO_ROOT / "backend_services" / "service_ai_vision" / "data" / "species_data.json",
    REPO_ROOT / "frontend_app" / "assets" / "data" / "species_data.json",
)


# Định nghĩa hàm main và các bước xử lý của hàm.
def main() -> None:
    # Validate the canonical source before replacing either generated copy.
    with SOURCE.open(encoding="utf-8") as source:
        # Gán giá trị cho catalog.
        catalog = json.load(source)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not isinstance(catalog, dict) or not catalog:
        # Báo lỗi để nơi gọi xử lý.
        raise ValueError(f"Expected a non-empty species object in {SOURCE}")

    # Duyệt lần lượt các phần tử qua target.
    for target in TARGETS:
        # Gọi target.parent.mkdir để thực hiện bước xử lý.
        target.parent.mkdir(parents=True, exist_ok=True)
        # Gọi shutil.copyfile để thực hiện bước xử lý.
        shutil.copyfile(SOURCE, target)
        # Gọi print để thực hiện bước xử lý.
        print(f"Synced {len(catalog)} species to {target.relative_to(REPO_ROOT)}")


# Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
if __name__ == "__main__":
    # Gọi main để thực hiện bước xử lý.
    main()
