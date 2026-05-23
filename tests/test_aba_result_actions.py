from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app


def build_aba_csv(path: Path, meta: str, rows: list[str]) -> Path:
    content = "\n".join([meta, "搜索词,搜索频率排名,品牌Top3,类目Top3", *rows])
    path.write_text(content, encoding="utf-8")
    return path


def test_aba_single_view_has_filter_and_selection_actions(tmp_path: Path):
    client = TestClient(create_app())
    csv_path = build_aba_csv(
        tmp_path / "single.csv",
        "site=DE,period=Month,report_date=2025-01-31,scope=full,file_type=full",
        ["dress,10,brand1,cat1", "shirt,20,brand2,cat2"],
    )
    with csv_path.open("rb") as handle:
        response = client.post("/aba/single-view", files={"aba_file": ("single.csv", handle, "text/csv")})
    assert response.status_code == 200
    assert "关键词包含" in response.text
    assert "排名最小值" in response.text
    assert "排名最大值" in response.text
    assert "全选当前页" in response.text
    assert "全选当前筛选结果" in response.text
    assert "复制已勾选" in response.text
    assert "导出已勾选" in response.text


def test_aba_compare_view_has_keyword_trend_links(tmp_path: Path):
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
    assert "/aba/trend-view?site=DE&scope=full&keyword=dress" in response.text
