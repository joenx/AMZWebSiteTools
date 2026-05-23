from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app


def build_aba_csv(path: Path, meta: str, rows: list[str]) -> Path:
    content = "\n".join([meta, "搜索词,搜索频率排名,品牌Top3,类目Top3", *rows])
    path.write_text(content, encoding="utf-8")
    return path


def test_aba_single_view_can_refilter_without_reupload(tmp_path: Path):
    client = TestClient(create_app())
    csv_path = build_aba_csv(
        tmp_path / "single.csv",
        "site=DE,period=Month,report_date=2025-01-31,scope=full,file_type=full",
        ["dress,10,brand1,cat1", "shirt,20,brand2,cat2"],
    )
    with csv_path.open("rb") as handle:
        first = client.post("/aba/single-view", files={"aba_file": ("single.csv", handle, "text/csv")})
    assert first.status_code == 200
    task_id = first.text.split('name="task_id" value="')[1].split('"')[0]

    second = client.post(
        "/aba/single-view",
        data={"task_id": task_id, "keyword_contains": "dress"},
    )
    assert second.status_code == 200
    assert "dress" in second.text
    assert "shirt" not in second.text


def test_aba_compare_view_can_refilter_without_reupload(tmp_path: Path):
    client = TestClient(create_app())
    base_path = build_aba_csv(
        tmp_path / "base.csv",
        "site=DE,period=Month,report_date=2025-01-31,scope=full,file_type=full",
        ["dress,10,brand1,cat1", "shirt,20,brand2,cat2"],
    )
    compare_path = build_aba_csv(
        tmp_path / "compare.csv",
        "site=DE,period=Month,report_date=2025-02-28,scope=full,file_type=full",
        ["dress,5,brand1,cat1", "shirt,40,brand2,cat2"],
    )
    with base_path.open("rb") as base_handle, compare_path.open("rb") as compare_handle:
        first = client.post(
            "/aba/compare-view",
            files={
                "base_file": ("base.csv", base_handle, "text/csv"),
                "compare_file": ("compare.csv", compare_handle, "text/csv"),
            },
        )
    assert first.status_code == 200
    task_id = first.text.split('name="task_id" value="')[1].split('"')[0]

    second = client.post(
        "/aba/compare-view",
        data={"task_id": task_id, "change_type": "上升"},
    )
    assert second.status_code == 200
    assert "dress" in second.text
    assert "shirt" not in second.text
