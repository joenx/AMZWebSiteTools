from pathlib import Path
import os

from fastapi.testclient import TestClient

from app.main import create_app


def build_aba_csv(path: Path, meta: str, rows: list[str]) -> Path:
    content = "\n".join([meta, "搜索词,搜索频率排名,品牌Top3,类目Top3", *rows])
    path.write_text(content, encoding="utf-8")
    return path


def test_aba_duplicate_action_overwrite_returns_message(tmp_path: Path):
    os.environ["ABA_HISTORY_DB_PATH"] = str(tmp_path / "history.db")
    client = TestClient(create_app())
    response = client.post(
        "/aba/import-history/duplicate-action",
        data={"action": "overwrite", "site": "DE", "period": "Month", "report_date": "2025-01-31", "scope": "full"},
    )
    assert response.status_code == 200
    assert "已执行覆盖" in response.text
    os.environ.pop("ABA_HISTORY_DB_PATH", None)


def test_aba_export_selection_uses_default_filename():
    client = TestClient(create_app())
    response = client.post(
        "/aba/export-selection",
        data={"export_type": "single", "keywords": ["dress"], "site": "DE", "period": "Month", "scope": "full"},
    )
    assert response.status_code == 200
    disposition = response.headers.get("content-disposition", "")
    assert "DE_Month_full_single" in disposition
