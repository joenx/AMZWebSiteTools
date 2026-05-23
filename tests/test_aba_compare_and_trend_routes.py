from pathlib import Path

from fastapi.testclient import TestClient

from app.services.aba_history_service import AbaHistoryService
from app.main import create_app


def build_aba_csv(path: Path, meta: str, rows: list[str]) -> Path:
    content = "\n".join([meta, "搜索词,搜索频率排名,品牌Top3,类目Top3", *rows])
    path.write_text(content, encoding="utf-8")
    return path


def test_aba_compare_view_renders_change_columns(tmp_path: Path):
    client = TestClient(create_app())
    base_path = build_aba_csv(
        tmp_path / "base.csv",
        "site=DE,period=Month,report_date=2025-01-31,scope=full,file_type=full",
        ["dress,10,brand1,cat1", "shirt,20,brand2,cat2"],
    )
    compare_path = build_aba_csv(
        tmp_path / "compare.csv",
        "site=DE,period=Month,report_date=2025-02-28,scope=full,file_type=full",
        ["dress,5,brand1,cat1", "coat,30,brand3,cat3"],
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
    assert "基准期排名" in response.text
    assert "对比期排名" in response.text
    assert "变化方向" in response.text
    assert "新晋词" in response.text
    assert "掉出榜单" in response.text


def test_aba_trend_view_reads_month_history(tmp_path: Path):
    db_path = tmp_path / "aba_history.db"
    history = AbaHistoryService(db_path)
    history.import_full(
        {"site": "DE", "period": "Month", "report_date": "2025-01-31", "scope": "full", "file_type": "full"},
        __import__("pandas").DataFrame([{"搜索词": "dress", "搜索频率排名": 10}]),
    )
    history.import_full(
        {"site": "DE", "period": "Month", "report_date": "2025-02-28", "scope": "full", "file_type": "full"},
        __import__("pandas").DataFrame([{"搜索词": "dress", "搜索频率排名": 8}]),
    )
    client = TestClient(create_app())
    response = client.get("/aba/trend-view", params={"site": "DE", "scope": "full", "keyword": "dress"})
    assert response.status_code == 200
    assert "月趋势" in response.text
