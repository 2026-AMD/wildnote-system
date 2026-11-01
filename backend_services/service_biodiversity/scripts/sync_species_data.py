"""Copy the canonical biodiversity catalog to the AI service and mobile app."""
from __future__ import annotations

import json
from pathlib import Path
import shutil

SERVICE_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = SERVICE_DIR.parents[1]
SOURCE = SERVICE_DIR / "data" / "species_data.json"
TARGETS = (
    REPO_ROOT / "backend_services" / "service_ai_vision" / "data" / "species_data.json",
    REPO_ROOT / "frontend_app" / "assets" / "data" / "species_data.json",
)


def main() -> None:
    # Validate the canonical source before replacing either generated copy.
    with SOURCE.open(encoding="utf-8") as source:
        catalog = json.load(source)
    if not isinstance(catalog, dict) or not catalog:
        raise ValueError(f"Expected a non-empty species object in {SOURCE}")

    for target in TARGETS:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SOURCE, target)
        print(f"Synced {len(catalog)} species to {target.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
