import uuid
from pathlib import Path

from app.storage.json_store import JsonStore


class AbaTaskService:
    def __init__(self, root: Path):
        self.root = root / "aba_tasks"
        self.store = JsonStore(self.root)

    def new_id(self) -> str:
        return uuid.uuid4().hex

    def save(self, task_id: str, payload: dict) -> None:
        self.store.save(f"{task_id}.json", payload)

    def load(self, task_id: str) -> dict:
        return self.store.load(f"{task_id}.json")
