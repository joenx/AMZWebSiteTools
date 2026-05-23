import shutil
import uuid
from pathlib import Path

from app.storage.json_store import JsonStore


class AbaPendingImportService:
    def __init__(self, root: Path):
        self.root = root / "aba_pending"
        self.store = JsonStore(self.root)

    def create(self, source_path: Path, meta: dict) -> str:
        pending_id = uuid.uuid4().hex
        target_dir = self.root / pending_id
        target_dir.mkdir(parents=True, exist_ok=True)
        copied_file = target_dir / source_path.name
        shutil.copy2(source_path, copied_file)
        self.store.save(f"{pending_id}.json", {"pending_id": pending_id, "file_path": str(copied_file), "meta": meta})
        return pending_id

    def load(self, pending_id: str) -> dict:
        return self.store.load(f"{pending_id}.json")
