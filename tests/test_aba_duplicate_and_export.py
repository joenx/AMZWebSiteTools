from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app


def build_aba_csv(path: Path, meta: str, rows: list[str]) -> Path:
    content = "\n".join([meta, "搜索词,搜索频率排名,品牌Top3,类目Top3", *rows])
    path.write_text(content, encoding="utf-8")
    return path


def test_aba_import_history_detects_duplicate_and_prompts_actions(tmp_path: Path):
    client = TestClient(create_app())
    csv_path = build_aba_csv(
        tmp_path / "dup.csv",
        "site=DE,period=Month,report_date=2025-01-31,scope=full,file_type=full",
        ["dress,10,brand1,cat1"],
    )
    with csv_path.open("rb") as handle:
        first = client.post("/aba/import-history", files={"aba_file": ("dup.csv", handle, "text/csv")})
    assert first.status_code == 200

    with csv_path.open("rb") as handle:
        second = client.post("/aba/import-history", files={"aba_file": ("dup.csv", handle, "text/csv")})
    assert second.status_code == 200
    assert "跳过" in second.text
    assert "覆盖" in second.text
    assert "取消" in second.text


def test_aba_single_view_export_returns_csv(tmp_path: Path):
    client = TestClient(create_app())
    csv_path = build_aba_csv(
        tmp_path / "single.csv",
        "site=DE,period=Month,report_date=2025-01-31,scope=full,file_type=full",
        ["dress,10,brand1,cat1", "shirt,20,brand2,cat2"],
    )
    with csv_path.open("rb") as handle:
        response = client.post("/aba/single-view", files={"aba_file": ("single.csv", handle, "text/csv")})
    assert response.status_code == 200
    export = client.post(
        "/aba/export-selection",
        data={"export_type": "single", "keywords": ["dress", "shirt"]},
    )
    assert export.status_code == 200
    assert export.headers["content-type"].startswith("text/csv")
