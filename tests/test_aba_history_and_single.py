from pathlib import Path
import os

from fastapi.testclient import TestClient

from app.main import create_app


def build_aba_csv(path: Path, meta: str, rows: list[str]) -> Path:
    content = "\n".join([meta, "搜索词,搜索频率排名,品牌Top3,类目Top3", *rows])
    path.write_text(content, encoding="utf-8")
    return path


def test_aba_import_history_accepts_full_file(tmp_path: Path):
    os.environ["ABA_HISTORY_DB_PATH"] = str(tmp_path / "history.db")
    client = TestClient(create_app())
    csv_path = build_aba_csv(
        tmp_path / "full.csv",
        "site=DE,period=Month,report_date=2025-01-31,scope=full,file_type=full",
        ["dress,10,brand1,cat1"],
    )
    with csv_path.open("rb") as handle:
        response = client.post(
            "/aba/import-history",
            files={"aba_file": ("full.csv", handle, "text/csv")},
        )
    assert response.status_code == 200
    assert "入库成功" in response.text
    os.environ.pop("ABA_HISTORY_DB_PATH", None)


def test_aba_import_history_rejects_filtered_file(tmp_path: Path):
    os.environ["ABA_HISTORY_DB_PATH"] = str(tmp_path / "history.db")
    client = TestClient(create_app())
    csv_path = build_aba_csv(
        tmp_path / "filtered.csv",
        "site=DE,period=Month,report_date=2025-01-31,scope=filtered,file_type=filtered",
        ["dress,10,brand1,cat1"],
    )
    with csv_path.open("rb") as handle:
        response = client.post(
            "/aba/import-history",
            files={"aba_file": ("filtered.csv", handle, "text/csv")},
        )
    assert response.status_code == 400
    assert "filtered 文件不能进入历史库" in response.text
    os.environ.pop("ABA_HISTORY_DB_PATH", None)


def test_aba_single_view_renders_keyword_and_rank(tmp_path: Path):
    client = TestClient(create_app())
    csv_path = build_aba_csv(
        tmp_path / "single.csv",
        "site=DE,period=Month,report_date=2025-01-31,scope=full,file_type=full",
        ["dress,10,brand1,cat1", "shirt,20,brand2,cat2"],
    )
    with csv_path.open("rb") as handle:
        response = client.post(
            "/aba/single-view",
            files={"aba_file": ("single.csv", handle, "text/csv")},
        )
    assert response.status_code == 200
    assert "关键词" in response.text
    assert "排名" in response.text
    assert "dress" in response.text
