from pathlib import Path
import os

from fastapi.testclient import TestClient

from app.main import create_app
from app.services.aba_history_service import AbaHistoryService


def build_aba_csv(path: Path, meta: str, rows: list[str]) -> Path:
    content = "\n".join([meta, "搜索词,搜索频率排名,品牌Top3,类目Top3", *rows])
    path.write_text(content, encoding="utf-8")
    return path


def test_aba_compare_view_rejects_full_vs_filtered(tmp_path: Path):
    client = TestClient(create_app())
    base_path = build_aba_csv(
        tmp_path / "base.csv",
        '报告范围=["每日"],选择日期=["2026-04-08"]',
        ["dress,10,brand1,cat1"],
    )
    compare_path = build_aba_csv(
        tmp_path / "filtered.csv",
        '报告范围=["每日"],选择日期=["2026-04-08"],搜索词=["women"]',
        ["dresses for women,59,brand1,cat1"],
    )
    with base_path.open("rb") as base_handle, compare_path.open("rb") as compare_handle:
        response = client.post(
            "/aba/compare-view",
            files={
                "base_file": ("base.csv", base_handle, "text/csv"),
                "compare_file": ("filtered.csv", compare_handle, "text/csv"),
            },
        )
    assert response.status_code == 400
    assert "full 和 filtered 不能直接比较" in response.text


def test_aba_duplicate_overwrite_replaces_snapshot_data(tmp_path: Path):
    db_path = tmp_path / "history.db"
    os.environ["ABA_HISTORY_DB_PATH"] = str(db_path)
    client = TestClient(create_app())
    first_path = build_aba_csv(
        tmp_path / "first.csv",
        "site=DE,period=Month,report_date=2025-01-31,scope=full,file_type=full",
        ["dress,10,brand1,cat1"],
    )
    second_path = build_aba_csv(
        tmp_path / "second.csv",
        "site=DE,period=Month,report_date=2025-01-31,scope=full,file_type=full",
        ["dress,5,brand1,cat1"],
    )
    with first_path.open("rb") as handle:
        client.post("/aba/import-history", files={"aba_file": ("first.csv", handle, "text/csv")})
    with second_path.open("rb") as handle:
        duplicate = client.post("/aba/import-history", files={"aba_file": ("second.csv", handle, "text/csv")})
    assert duplicate.status_code == 200
    marker = 'name="pending_id" value="'
    pending_id = duplicate.text.split(marker, 1)[1].split('"', 1)[0]
    overwrite = client.post(
        "/aba/import-history/duplicate-action",
        data={
            "action": "overwrite",
            "pending_id": pending_id,
            "site": "DE",
            "period": "Month",
            "report_date": "2025-01-31",
            "scope": "full",
        },
    )
    assert overwrite.status_code == 200
    history = AbaHistoryService(db_path).load_all()
    assert list(history["rank_value"]) == [5]
    os.environ.pop("ABA_HISTORY_DB_PATH", None)


def test_aba_trend_export_returns_csv(tmp_path: Path):
    db_path = tmp_path / "history.db"
    os.environ["ABA_HISTORY_DB_PATH"] = str(db_path)
    history = AbaHistoryService(db_path)
    history.import_full(
        {"site": "DE", "period": "Month", "report_date": "2025-01-31", "scope": "full", "file_type": "full"},
        __import__("pandas").DataFrame([{"搜索词": "dress", "搜索频率排名": 10}]),
    )
    client = TestClient(create_app())
    response = client.get("/aba/trend-export", params={"site": "DE", "scope": "full", "keyword": "dress"})
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    os.environ.pop("ABA_HISTORY_DB_PATH", None)
