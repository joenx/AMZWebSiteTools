from pathlib import Path

from app.domain.models import SiteSettings
from app.storage.json_store import JsonStore


class SiteSettingsService:
    def __init__(self, root: Path):
        self.root = root
        self.store = JsonStore(root)

    def save(self, settings: SiteSettings) -> None:
        self.store.save(f"{settings.site_code}.json", settings.model_dump(mode="json"))

    def load(self, site_code: str) -> SiteSettings:
        return SiteSettings.model_validate(self.store.load(f"{site_code}.json"))

    def list_all(self) -> list[SiteSettings]:
        results: list[SiteSettings] = []
        if not self.root.exists():
            return results
        for path in sorted(self.root.glob("*.json")):
            results.append(SiteSettings.model_validate_json(path.read_text(encoding="utf-8")))
        return results
