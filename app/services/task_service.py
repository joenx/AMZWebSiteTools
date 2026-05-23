import shutil
import uuid
from pathlib import Path

from app.domain.tasks import TaskRecord
from app.storage.json_store import JsonStore


class TaskService:
    def __init__(self, root: Path):
        self.root = root
        self.store = JsonStore(root)

    def create(self, record: TaskRecord) -> TaskRecord:
        self.store.save(f"{record.task_id}/task.json", record.model_dump(mode="json"))
        return record

    def new_id(self) -> str:
        return uuid.uuid4().hex

    def load(self, task_id: str) -> TaskRecord:
        return TaskRecord.model_validate(self.store.load(f"{task_id}/task.json"))

    def save(self, record: TaskRecord) -> None:
        self.store.save(f"{record.task_id}/task.json", record.model_dump(mode="json"))

    def copy_template_into_task(self, task_id: str, source_path: Path) -> Path:
        target_dir = self.root / task_id
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = target_dir / source_path.name
        shutil.copy2(source_path, target_path)
        return target_path
