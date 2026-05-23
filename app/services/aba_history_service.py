from pathlib import Path
import sqlite3

import pandas as pd


class AbaHistoryService:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._ensure_schema()

    def _ensure_schema(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS aba_history (
                    site TEXT,
                    period TEXT,
                    report_date TEXT,
                    scope TEXT,
                    file_type TEXT,
                    keyword TEXT,
                    rank_value INTEGER,
                    raw_json TEXT
                )
                """
            )

    def import_full(self, meta: dict, df: pd.DataFrame) -> None:
        with sqlite3.connect(self.db_path) as conn:
            for _, row in df.iterrows():
                conn.execute(
                    """
                    INSERT INTO aba_history(site, period, report_date, scope, file_type, keyword, rank_value, raw_json)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        meta["site"],
                        meta["period"],
                        meta["report_date"],
                        meta["scope"],
                        meta["file_type"],
                        row["搜索词"],
                        int(row["搜索频率排名"]),
                        row.to_json(force_ascii=False),
                    ),
                )

    def load_all(self) -> pd.DataFrame:
        with sqlite3.connect(self.db_path) as conn:
            return pd.read_sql_query("SELECT * FROM aba_history", conn)

    def exists_snapshot(self, meta: dict) -> bool:
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                """
                SELECT 1
                FROM aba_history
                WHERE site = ? AND period = ? AND report_date = ? AND scope = ?
                LIMIT 1
                """,
                (meta["site"], meta["period"], meta["report_date"], meta["scope"]),
            ).fetchone()
            return row is not None

    def delete_snapshot(self, meta: dict) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                DELETE FROM aba_history
                WHERE site = ? AND period = ? AND report_date = ? AND scope = ?
                """,
                (meta["site"], meta["period"], meta["report_date"], meta["scope"]),
            )
