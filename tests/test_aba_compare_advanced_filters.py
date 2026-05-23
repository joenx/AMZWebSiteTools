from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app


def build_aba_csv(path: Path, meta: str, rows: list[str]) -> Path:
    content = "\n".join([meta, "搜索词,搜索频率排名,品牌Top3,类目Top3", *rows])
    path.write_text(content, encoding="utf-8")
    return path


def test_aba_compare_view_filters_by_compare_rank_and_delta_range(tmp_path: Path):
    client = TestClient(create_app())
    base_path = build_aba_csv(
        tmp_path / "base.csv",
        "site=DE,period=Month,report_date=2025-01-31,scope=full,file_type=full",
        ["dress,10,brand1,cat1", "shirt,50,brand2,cat2", "coat,100,brand3,cat3"],
    )
    compare_path = build_aba_csv(
        tmp_path / "compare.csv",
        "site=DE,period=Month,report_date=2025-02-28,scope=full,file_type=full",
        ["dress,5,brand1,cat1", "shirt,80,brand2,cat2", "coat,90,brand3,cat3"],
    )
    with base_path.open("rb") as base_handle, compare_path.open("rb") as compare_handle:
        response = client.post(
            "/aba/compare-view",
            data={
                "compare_rank_min": "1",
                "compare_rank_max": "20",
                "change_value_min": "1",
                "change_value_max": "10",
            },
            files={
                "base_file": ("base.csv", base_handle, "text/csv"),
                "compare_file": ("compare.csv", compare_handle, "text/csv"),
            },
        )
    assert response.status_code == 200
    assert "dress" in response.text
    assert "shirt" not in response.text
    assert "coat" not in response.text
