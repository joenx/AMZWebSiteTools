from pathlib import Path

from openpyxl import load_workbook

from app.domain.models import ColumnRole, SiteSettings
from app.services.workbook_utils import safe_close_workbook


class FillRuntimeService:
    def build_rows(self, workbook_path: Path, settings: SiteSettings) -> list[dict]:
        wb = load_workbook(workbook_path, read_only=True, keep_vba=True, data_only=False)
        try:
            ws = wb[settings.worksheet_name]
            mappings = {mapping.role: mapping for mapping in settings.column_mappings}
            field_mappings = {mapping.field_name: mapping for mapping in settings.column_mappings}
            rows: list[dict] = []
            for row_idx in range(settings.data_start_row, ws.max_row + 1):
                values = [ws.cell(row_idx, col_idx).value for col_idx in range(1, ws.max_column + 1)]
                if any(value not in (None, "") for value in values):
                    role_value = str(ws[f"{mappings[ColumnRole.PARENT_CHILD].excel_column}{row_idx}"].value or "").strip().lower()
                    source_values: dict[str, str] = {}
                    for field_name, mapping in field_mappings.items():
                        source_values[field_name] = str(ws[f"{mapping.excel_column}{row_idx}"].value or "")
                    rows.append(
                        {
                            "link_index": len(rows) + 1,
                            "worksheet_row": row_idx,
                            "role": "parent" if role_value == "parent" else "child",
                            "source_values": source_values,
                        }
                    )
            return rows
        finally:
            safe_close_workbook(wb)
