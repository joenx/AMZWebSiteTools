from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app


def build_aba_csv(path: Path, meta: str, rows: list[str]) -> Path:
    content = "\n".join([meta, "搜索词,搜索频率排名,品牌Top3,类目Top3", *rows])
    path.write_text(content, encoding="utf-8")
    return path


def test_aba_single_view_applies_keyword_and_rank_filters(tmp_path: Path):
    client = TestClient(create_app())
    csv_path = build_aba_csv(
        tmp_path / "single.csv",
        "site=DE,period=Month,report_date=2025-01-31,scope=full,file_type=full",
        ["dress,10,brand1,cat1", "shirt,20,brand2,cat2", "dress shoes,120,brand3,cat3"],
    )
    with csv_path.open("rb") as handle:
        response = client.post(
            "/aba/single-view",
            data={"keyword_contains": "dress", "rank_min": "1", "rank_max": "50"},
            files={"aba_file": ("single.csv", handle, "text/csv")},
        )
    assert response.status_code == 200
    assert "dress" in response.text
    assert "shirt" not in response.text
    assert "dress shoes" not in response.text
