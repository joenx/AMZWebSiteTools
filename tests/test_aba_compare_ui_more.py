from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app


def build_aba_csv(path: Path, meta: str, rows: list[str]) -> Path:
    content = "\n".join([meta, "搜索词,搜索频率排名,品牌Top3,类目Top3", *rows])
    path.write_text(content, encoding="utf-8")
    return path


def test_aba_compare_view_shows_filtered_selection_button(tmp_path: Path):
    client = TestClient(create_app())
    base_path = build_aba_csv(
        tmp_path / "base.csv",
        "site=DE,period=Month,report_date=2025-01-31,scope=full,file_type=full",
        ["dress,10,brand1,cat1"],
    )
    compare_path = build_aba_csv(
        tmp_path / "compare.csv",
        "site=DE,period=Month,report_date=2025-02-28,scope=full,file_type=full",
        ["dress,5,brand1,cat1"],
    )
    with base_path.open("rb") as base_handle, compare_path.open("rb") as compare_handle:
        response = client.post(
            "/aba/compare-view",
            files={
                "base_file": ("base.csv", base_handle, "text/csv"),
                "compare_file": ("compare.csv", compare_handle, "text/csv"),
            },
        )
    assert response.status_code == 200
    assert "全选当前筛选结果" in response.text


def test_aba_trend_view_shows_export_button(tmp_path: Path):
    from app.services.aba_history_service import AbaHistoryService
    import os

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
    assert "/aba/trend-export?site=DE&scope=full&keyword=dress" in response.text
    os.environ.pop("ABA_HISTORY_DB_PATH", None)
