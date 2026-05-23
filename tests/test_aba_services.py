from pathlib import Path

import pandas as pd

from app.services.aba_service import AbaCompareService, AbaFileService, AbaTrendService


def build_aba_csv(path: Path, meta: dict[str, str], rows: list[dict]) -> Path:
    lines = [
        f"site={meta['site']},period={meta['period']},report_date={meta['report_date']},scope={meta['scope']},file_type={meta['file_type']}",
        "搜索词,搜索频率排名,品牌Top3,类目Top3",
    ]
    for row in rows:
        lines.append(f"{row['搜索词']},{row['搜索频率排名']},{row.get('品牌Top3','')},{row.get('类目Top3','')}")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def test_aba_file_service_parses_metadata_and_rows(tmp_path: Path):
    csv_path = build_aba_csv(
        tmp_path / "single.csv",
        {"site": "DE", "period": "Month", "report_date": "2025-01-31", "scope": "full", "file_type": "full"},
        [{"搜索词": "dress", "搜索频率排名": 10}],
    )
    parsed = AbaFileService().load_csv(csv_path)
    assert parsed["meta"]["site"] == "DE"
    assert parsed["meta"]["period"] == "Month"
    assert len(parsed["rows"]) == 1
    assert parsed["rows"][0]["搜索词"] == "dress"


def test_aba_compare_service_marks_rank_changes_new_and_dropped():
    base_df = pd.DataFrame(
        [
            {"搜索词": "dress", "搜索频率排名": 10},
            {"搜索词": "shirt", "搜索频率排名": 20},
        ]
    )
    compare_df = pd.DataFrame(
        [
            {"搜索词": "dress", "搜索频率排名": 5},
            {"搜索词": "coat", "搜索频率排名": 30},
        ]
    )
    result = AbaCompareService().compare(base_df, compare_df)
    by_keyword = {row["关键词"]: row for row in result}
    assert by_keyword["dress"]["变化方向"] == "上升"
    assert by_keyword["coat"]["新晋词"] is True
    assert by_keyword["shirt"]["掉出榜单"] is True


def test_aba_trend_service_returns_month_rows_for_keyword():
    df = pd.DataFrame(
        [
            {"site": "DE", "scope": "full", "period": "Month", "report_date": "2025-01-31", "搜索词": "dress", "搜索频率排名": 10},
            {"site": "DE", "scope": "full", "period": "Month", "report_date": "2025-02-28", "搜索词": "dress", "搜索频率排名": 8},
            {"site": "DE", "scope": "full", "period": "Month", "report_date": "2025-02-28", "搜索词": "shirt", "搜索频率排名": 30},
        ]
    )
    trend = AbaTrendService().build_trend(df, site="DE", scope="full", keyword="dress")
    assert len(trend) == 2
    assert trend[0]["搜索频率排名"] == 10
    assert trend[1]["搜索频率排名"] == 8
