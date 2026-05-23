from pathlib import Path

from openpyxl import load_workbook

from app.domain.models import ScannedColumn, TemplateScanResult
from app.services.workbook_utils import safe_close_workbook


class TemplateScanService:
    def scan_workbook(self, workbook_path: Path) -> dict[str, TemplateScanResult]:
        wb = load_workbook(workbook_path, read_only=True, keep_vba=True, data_only=False)
        try:
            results: dict[str, TemplateScanResult] = {}
            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                columns: list[ScannedColumn] = []
                for col_idx in range(1, ws.max_column + 1):
                    display_name = ws.cell(2, col_idx).value
                    field_name = ws.cell(3, col_idx).value
                    if display_name or field_name:
                        columns.append(
                            ScannedColumn(
                                excel_column=ws.cell(2, col_idx).column_letter,
                                display_name=str(display_name or ""),
                                field_name=str(field_name or ""),
                            )
                        )
                results[sheet_name] = TemplateScanResult(
                    sheet_names=list(wb.sheetnames),
                    data_start_row=4,
                    columns=columns,
                )
            return results
        finally:
            safe_close_workbook(wb)

    def scan(self, workbook_path: Path, worksheet_name: str) -> TemplateScanResult:
        return self.scan_workbook(workbook_path)[worksheet_name]
