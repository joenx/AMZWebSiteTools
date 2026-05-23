from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app


def build_aba_csv(path: Path, meta: str, rows: list[str]) -> Path:
    content = "\n".join([meta, "搜索词,搜索频率排名,品牌Top3,类目Top3", *rows])
    path.write_text(content, encoding="utf-8")
    return path


def test_aba_compare_view_shows_summary_counts(tmp_path: Path):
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
    assert "总数" in response.text
    assert "上升" in response.text
    assert "下降" in response.text
    assert "新晋" in response.text
    assert "掉出" in response.text


def test_aba_trend_page_shows_query_form():
    client = TestClient(create_app())
    response = client.get("/aba/trend")
    assert response.status_code == 200
    assert "站点" in response.text
    assert "数据范围" in response.text
    assert "关键词" in response.text
    assert "查看月趋势" in response.text
