from pathlib import Path

from app.domain.schemes import FillScheme
from app.storage.json_store import JsonStore


class FillSchemeService:
    def __init__(self, root: Path):
        self.root = root
        self.store = JsonStore(root)

    def save(self, site_code: str, name: str, selected_fields: list[str]) -> None:
        scheme = FillScheme(site_code=site_code, name=name, selected_fields=selected_fields)
        self.store.save(f"{site_code}/{name}.json", scheme.model_dump(mode="json"))

    def load(self, site_code: str, name: str) -> FillScheme:
        return FillScheme.model_validate(self.store.load(f"{site_code}/{name}.json"))

    def list_for_site(self, site_code: str) -> list[FillScheme]:
        site_dir = self.root / site_code
        if not site_dir.exists():
            return []
        return [
            FillScheme.model_validate_json(path.read_text(encoding="utf-8"))
            for path in sorted(site_dir.glob("*.json"))
        ]
