from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app


def build_aba_csv(path: Path, meta: str, rows: list[str]) -> Path:
    content = "\n".join([meta, "搜索词,搜索频率排名,品牌Top3,类目Top3", *rows])
    path.write_text(content, encoding="utf-8")
    return path


def test_aba_single_export_contains_keyword_and_rank_columns(tmp_path: Path):
    client = TestClient(create_app())
    csv_path = build_aba_csv(
        tmp_path / "single.csv",
        "site=DE,period=Month,report_date=2025-01-31,scope=full,file_type=full",
        ["dress,10,brand1,cat1", "shirt,20,brand2,cat2"],
    )
    with csv_path.open("rb") as handle:
        response = client.post("/aba/single-view", files={"aba_file": ("single.csv", handle, "text/csv")})
    task_id = response.text.split('name="task_id" value="')[1].split('"')[0]
    export = client.post(
        "/aba/export-selection",
        data={"task_id": task_id, "export_type": "single", "keywords": ["dress"]},
    )
    text = export.content.decode("utf-8")
    assert "关键词,排名" in text
    assert "dress,10" in text


def test_aba_compare_export_contains_compare_columns(tmp_path: Path):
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
    task_id = response.text.split('name="task_id" value="')[1].split('"')[0]
    export = client.post(
        "/aba/export-selection",
        data={"task_id": task_id, "export_type": "compare", "keywords": ["dress"]},
    )
    text = export.content.decode("utf-8")
    assert "关键词,基准期排名,对比期排名,排名变化值,变化方向,新晋词,掉出榜单" in text
    assert "dress,10,5,5,上升" in text
