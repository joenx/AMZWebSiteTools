from pathlib import Path

from openpyxl import Workbook, load_workbook

from app.domain.models import SiteSettings
from app.domain.tasks import TaskRecord
from app.services.workbook_utils import safe_close_workbook


class InfoSheetWorkbookService:
    META_SHEET = "_meta"
    DATA_SHEET = "Information"

    def export_sheet(self, task: TaskRecord, settings: SiteSettings, output_path: Path) -> Path:
        wb = Workbook()
        ws = wb.active
        ws.title = self.DATA_SHEET

        selected_mappings = [mapping for mapping in settings.column_mappings if mapping.field_name in task.selected_fields]
        for col_idx, mapping in enumerate(selected_mappings, start=1):
            ws.cell(1, col_idx, mapping.display_name)
            ws.cell(2, col_idx, mapping.field_name)

        for row_idx, task_row in enumerate(task.rows, start=3):
            for col_idx, mapping in enumerate(selected_mappings, start=1):
                ws.cell(row_idx, col_idx, task_row.source_values.get(mapping.field_name, ""))

        meta = wb.create_sheet(self.META_SHEET)
        meta.sheet_state = "hidden"
        meta["A1"] = "task_id"
        meta["B1"] = task.task_id
        meta["A2"] = "site_code"
        meta["B2"] = task.site_code
        meta["A3"] = "worksheet_name"
        meta["B3"] = task.worksheet_name
        meta["A4"] = "selected_fields"
        meta["B4"] = ",".join(task.selected_fields)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        wb.save(output_path)
        safe_close_workbook(wb)
        return output_path

    def load_sheet(self, input_path: Path) -> dict:
        wb = load_workbook(input_path)
        try:
            meta = wb[self.META_SHEET]
            data_ws = wb[self.DATA_SHEET]
            task_id = str(meta["B1"].value or "")
            selected_fields = [part for part in str(meta["B4"].value or "").split(",") if part]
            rows: list[dict] = []
            for row_idx in range(3, data_ws.max_row + 1):
                row = {}
                for col_idx, field_name in enumerate(selected_fields, start=1):
                    row[field_name] = str(data_ws.cell(row_idx, col_idx).value or "").strip()
                rows.append(row)
            return {"task_id": task_id, "selected_fields": selected_fields, "rows": rows}
        finally:
            safe_close_workbook(wb)
