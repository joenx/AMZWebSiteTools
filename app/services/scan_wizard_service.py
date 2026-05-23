import shutil
import uuid
from pathlib import Path

from app.domain.wizard import TemplateScanWizardRecord
from app.storage.json_store import JsonStore


class ScanWizardService:
    def __init__(self, root: Path):
        self.root = root
        self.store = JsonStore(root / "wizard")

    def new_id(self) -> str:
        return uuid.uuid4().hex

    def create_scan_file(self, scan_id: str, source_path: Path) -> Path:
        target_dir = self.root / "wizard" / scan_id
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = target_dir / source_path.name
        shutil.copy2(source_path, target_path)
        return target_path

    def save(self, record: TemplateScanWizardRecord) -> None:
        self.store.save(f"{record.scan_id}.json", record.model_dump(mode="json"))

    def load(self, scan_id: str) -> TemplateScanWizardRecord:
        return TemplateScanWizardRecord.model_validate(self.store.load(f"{scan_id}.json"))
