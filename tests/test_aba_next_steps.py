from pathlib import Path
import os

from fastapi.testclient import TestClient

from app.main import create_app
from app.services.aba_history_service import AbaHistoryService


def build_aba_csv(path: Path, meta: str, rows: list[str]) -> Path:
    content = "\n".join([meta, "搜索词,搜索频率排名,品牌Top3,类目Top3", *rows])
    path.write_text(content, encoding="utf-8")
    return path


def test_aba_duplicate_action_overwrite_updates_snapshot(tmp_path: Path):
    db_path = tmp_path / "history.db"
    os.environ["ABA_HISTORY_DB_PATH"] = str(db_path)
    history = AbaHistoryService(db_path)
    history.import_full(
        {"site": "DE", "period": "Month", "report_date": "2025-01-31", "scope": "full", "file_type": "full"},
        __import__("pandas").DataFrame([{"搜索词": "dress", "搜索频率排名": 10}]),
    )
    client = TestClient(create_app())
    response = client.post(
        "/aba/import-history/duplicate-action",
        data={"action": "overwrite", "site": "DE", "period": "Month", "report_date": "2025-01-31", "scope": "full"},
    )
    assert response.status_code == 200
    assert "已执行覆盖" in response.text
    os.environ.pop("ABA_HISTORY_DB_PATH", None)


def test_aba_trend_page_includes_chart_container(tmp_path: Path):
    db_path = tmp_path / "history.db"
    os.environ["ABA_HISTORY_DB_PATH"] = str(db_path)
    history = AbaHistoryService(db_path)
    history.import_full(
        {"site": "DE", "period": "Month", "report_date": "2025-01-31", "scope": "full", "file_type": "full"},
        __import__("pandas").DataFrame([{"搜索词": "dress", "搜索频率排名": 10}]),
    )
    client = TestClient(create_app())
    response = client.get("/aba/trend-view", params={"site": "DE", "scope": "full", "keyword": "dress"})
    assert response.status_code == 200
    assert 'id="trend-chart"' in response.text
    os.environ.pop("ABA_HISTORY_DB_PATH", None)


def test_aba_single_view_includes_selection_hook(tmp_path: Path):
    client = TestClient(create_app())
    csv_path = build_aba_csv(
        tmp_path / "single.csv",
        "site=DE,period=Month,report_date=2025-01-31,scope=full,file_type=full",
        ["dress,10,brand1,cat1"],
    )
    with csv_path.open("rb") as handle:
        response = client.post("/aba/single-view", files={"aba_file": ("single.csv", handle, "text/csv")})
    assert response.status_code == 200
    assert 'data-aba-select-all-page="single"' in response.text
