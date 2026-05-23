from pathlib import Path
import os

from fastapi.testclient import TestClient

from app.main import create_app


def build_aba_csv(path: Path, meta: str, rows: list[str]) -> Path:
    content = "\n".join([meta, "搜索词,搜索频率排名,品牌Top3,类目Top3", *rows])
    path.write_text(content, encoding="utf-8")
    return path


def test_aba_duplicate_action_skip_returns_skip_message(tmp_path: Path):
    os.environ["ABA_HISTORY_DB_PATH"] = str(tmp_path / "history.db")
    client = TestClient(create_app())
    csv_path = build_aba_csv(
        tmp_path / "dup.csv",
        "site=DE,period=Month,report_date=2025-01-31,scope=full,file_type=full",
        ["dress,10,brand1,cat1"],
    )
    with csv_path.open("rb") as handle:
        client.post("/aba/import-history", files={"aba_file": ("dup.csv", handle, "text/csv")})
    response = client.post(
        "/aba/import-history/duplicate-action",
        data={"action": "skip", "site": "DE", "period": "Month", "report_date": "2025-01-31", "scope": "full"},
    )
    assert response.status_code == 200
    assert "已跳过重复快照" in response.text
    os.environ.pop("ABA_HISTORY_DB_PATH", None)


def test_aba_duplicate_action_cancel_returns_cancel_message(tmp_path: Path):
    os.environ["ABA_HISTORY_DB_PATH"] = str(tmp_path / "history.db")
    client = TestClient(create_app())
    response = client.post(
        "/aba/import-history/duplicate-action",
        data={"action": "cancel", "site": "DE", "period": "Month", "report_date": "2025-01-31", "scope": "full"},
    )
    assert response.status_code == 200
    assert "已取消入库" in response.text
    os.environ.pop("ABA_HISTORY_DB_PATH", None)
