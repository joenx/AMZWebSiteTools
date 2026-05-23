from pathlib import Path

import pandas as pd


class AbaFileService:
    def load_csv(self, path: Path) -> dict:
        lines = path.read_text(encoding="utf-8").splitlines()
        meta_line = lines[0]
        meta = self.parse_meta(meta_line, path.name)
        df = pd.read_csv(path, skiprows=1)
        return {"meta": meta, "rows": df.to_dict(orient="records"), "dataframe": df}

    @staticmethod
    def parse_meta(meta_line: str, file_name: str) -> dict:
        meta = {"raw_meta": meta_line, "file_name": file_name}
        if "site=" in meta_line:
            for part in meta_line.split(","):
                if "=" in part:
                    key, value = part.split("=", 1)
                    meta[key.strip()] = value.strip()
            meta.setdefault("filter_text", "")
            return meta

        if "搜索词=[" in meta_line:
            meta["scope"] = "filtered"
            meta["filter_text"] = meta_line.split('搜索词=["', 1)[1].split('"]', 1)[0]
        else:
            meta["scope"] = "full"
            meta["filter_text"] = ""

        if '报告范围=["每日"]' in meta_line:
            meta["period"] = "Day"
        elif '报告范围=["每周"]' in meta_line:
            meta["period"] = "Week"
        elif '报告范围=["每月"]' in meta_line:
            meta["period"] = "Month"
        elif '报告范围=["每季度"]' in meta_line:
            meta["period"] = "Quarter"
        else:
            meta["period"] = ""

        upper_name = file_name.upper()
        if upper_name.startswith("US_"):
            meta["site"] = "US"
        elif upper_name.startswith("DE_"):
            meta["site"] = "DE"
        elif upper_name.startswith("FR_"):
            meta["site"] = "FR"
        else:
            meta["site"] = ""
        return meta


class AbaCompareService:
    def validate_compare_meta(self, base_meta: dict, compare_meta: dict) -> str | None:
        if base_meta.get("scope") != compare_meta.get("scope"):
            return "full 和 filtered 不能直接比较"
        if base_meta.get("site") != compare_meta.get("site"):
            return "不同站点不能比较"
        if base_meta.get("period") != compare_meta.get("period"):
            return "不同周期不能比较"
        if base_meta.get("scope") == "filtered" and base_meta.get("filter_text") != compare_meta.get("filter_text"):
            return "filtered 文件比较时筛选词必须相同"
        return None

    def compare(self, base_df: pd.DataFrame, compare_df: pd.DataFrame) -> list[dict]:
        base_map = {row["搜索词"]: row["搜索频率排名"] for _, row in base_df.iterrows()}
        compare_map = {row["搜索词"]: row["搜索频率排名"] for _, row in compare_df.iterrows()}
        keywords = sorted(set(base_map) | set(compare_map))
        results = []
        for keyword in keywords:
            base_rank = base_map.get(keyword)
            compare_rank = compare_map.get(keyword)
            new_entry = base_rank is None and compare_rank is not None
            dropped = base_rank is not None and compare_rank is None
            if new_entry or dropped:
                change_value = "--"
                direction = "新晋" if new_entry else "掉出"
            else:
                delta = base_rank - compare_rank
                change_value = delta
                direction = "上升" if delta > 0 else "下降" if delta < 0 else "不变"
            results.append(
                {
                    "关键词": keyword,
                    "基准期排名": base_rank if base_rank is not None else "--",
                    "对比期排名": compare_rank if compare_rank is not None else "--",
                    "排名变化值": change_value,
                    "变化方向": direction,
                    "新晋词": new_entry,
                    "掉出榜单": dropped,
                }
            )
        return results


class AbaTrendService:
    def build_trend(self, history_df: pd.DataFrame, site: str, scope: str, keyword: str) -> list[dict]:
        keyword_col = "搜索词" if "搜索词" in history_df.columns else "keyword"
        rank_col = "搜索频率排名" if "搜索频率排名" in history_df.columns else "rank_value"
        filtered = history_df[
            (history_df["site"] == site)
            & (history_df["scope"] == scope)
            & (history_df["period"] == "Month")
            & (history_df[keyword_col] == keyword)
        ].sort_values("report_date")
        result = filtered[["report_date", keyword_col, rank_col]].copy()
        result = result.rename(columns={keyword_col: "搜索词", rank_col: "搜索频率排名"})
        return result.to_dict(orient="records")

    def build_svg(self, rows: list[dict]) -> str:
        if not rows:
            return ""
        width = 640
        height = 240
        padding = 32
        plot_width = width - padding * 2
        plot_height = height - padding * 2
        ranks = [int(row["搜索频率排名"]) for row in rows]
        min_rank = min(ranks)
        max_rank = max(ranks)
        span = max(max_rank - min_rank, 1)

        points = []
        for idx, row in enumerate(rows):
            x = padding + (plot_width * idx / max(len(rows) - 1, 1))
            y = padding + ((int(row["搜索频率排名"]) - min_rank) / span) * plot_height
            points.append(f"{x:.1f},{y:.1f}")

        svg = [
            f'<svg id="trend-chart-svg" viewBox="0 0 {width} {height}" width="100%" height="{height}" xmlns="http://www.w3.org/2000/svg">',
            f'<rect x="0" y="0" width="{width}" height="{height}" fill="#f8fafc" rx="12" />',
            f'<line x1="{padding}" y1="{padding}" x2="{padding}" y2="{height-padding}" stroke="#94a3b8" />',
            f'<line x1="{padding}" y1="{height-padding}" x2="{width-padding}" y2="{height-padding}" stroke="#94a3b8" />',
            f'<polyline fill="none" stroke="#2563eb" stroke-width="3" points="{" ".join(points)}" />',
        ]
        for idx, row in enumerate(rows):
            x = padding + (plot_width * idx / max(len(rows) - 1, 1))
            y = padding + ((int(row["搜索频率排名"]) - min_rank) / span) * plot_height
            svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="#1d4ed8" />')
            svg.append(f'<text x="{x:.1f}" y="{height-padding+18}" text-anchor="middle" font-size="12" fill="#334155">{row["report_date"]}</text>')
        svg.append(f'<text x="{padding}" y="{padding-8}" font-size="12" fill="#334155">排名数字越小越靠前</text>')
        svg.append("</svg>")
        return "".join(svg)
