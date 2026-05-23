from pathlib import Path

import pandas as pd

from app.services.aba_service import AbaCompareService, AbaFileService


def build_realistic_aba_csv(path: Path, meta_line: str, rows: list[str]) -> Path:
    lines = [
        meta_line,
        "搜索频率排名,搜索词,品牌Top3,类目Top3,报告日期",
        *rows,
    ]
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def test_aba_file_service_detects_filtered_scope_from_meta(tmp_path: Path):
    csv_path = build_realistic_aba_csv(
        tmp_path / "filtered.csv",
        '报告范围=["每日"],选择日期=["2026-04-08"],搜索词=["women"]',
        ['59,dresses for women,brand1,cat1,2026-04-08'],
    )
    parsed = AbaFileService().load_csv(csv_path)
    assert parsed["meta"]["scope"] == "filtered"
    assert parsed["meta"]["filter_text"] == "women"


def test_aba_file_service_detects_full_scope_from_meta(tmp_path: Path):
    csv_path = build_realistic_aba_csv(
        tmp_path / "full.csv",
        '报告范围=["每周"],选择周=["周 7 | 2026-02-08 - 2026-02-14 2026"]',
        ['3,fallout,brand1,cat1,2026-02-14'],
    )
    parsed = AbaFileService().load_csv(csv_path)
    assert parsed["meta"]["scope"] == "full"
    assert parsed["meta"]["period"] == "Week"


def test_aba_compare_service_rejects_full_vs_filtered():
    base_meta = {"site": "DE", "period": "Week", "scope": "full", "filter_text": ""}
    compare_meta = {"site": "DE", "period": "Week", "scope": "filtered", "filter_text": "women"}
    error = AbaCompareService().validate_compare_meta(base_meta, compare_meta)
    assert error == "full 和 filtered 不能直接比较"


def test_aba_compare_service_rejects_filtered_with_different_filter_text():
    base_meta = {"site": "US", "period": "Day", "scope": "filtered", "filter_text": "women"}
    compare_meta = {"site": "US", "period": "Day", "scope": "filtered", "filter_text": "dress"}
    error = AbaCompareService().validate_compare_meta(base_meta, compare_meta)
    assert error == "filtered 文件比较时筛选词必须相同"
