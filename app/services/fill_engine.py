import shutil
from pathlib import Path

from openpyxl import load_workbook

from app.domain.models import ColumnRole, SiteSettings
from app.services.validation_service import ValidationService
from app.services.workbook_utils import safe_close_workbook


class FillEngine:
    def __init__(self):
        self.validation_service = ValidationService()

    def apply_fill(
        self,
        source_path: Path,
        output_path: Path,
        settings: SiteSettings,
        selected_fields: list[str],
        filled_rows: list[dict],
    ) -> None:
        shutil.copy2(source_path, output_path)
        wb = load_workbook(output_path, keep_vba=True)
        try:
            ws = wb[settings.worksheet_name]
            mapping_by_field = {mapping.field_name: mapping for mapping in settings.column_mappings}
            title_mapping = mapping_by_field["item_name"]
            parent_child_mapping = next(mapping for mapping in settings.column_mappings if mapping.role == ColumnRole.PARENT_CHILD)
            color_mapping = next(mapping for mapping in settings.column_mappings if mapping.role == ColumnRole.COLOR)
            size_mapping = next(mapping for mapping in settings.column_mappings if mapping.role == ColumnRole.SIZE)

            for offset, filled in enumerate(filled_rows, start=settings.data_start_row):
                role_value = str(ws[f"{parent_child_mapping.excel_column}{offset}"].value or "").strip().lower()
                role = "parent" if role_value == "parent" else "child"
                for field_name in selected_fields:
                    if field_name != "item_name":
                        mapping = mapping_by_field[field_name]
                        ws[f"{mapping.excel_column}{offset}"] = filled.get(field_name, "")
                        continue

                    base_title = filled.get("item_name", "")
                    if role == "parent":
                        ws[f"{title_mapping.excel_column}{offset}"] = base_title
                    else:
                        color_value = str(ws[f"{color_mapping.excel_column}{offset}"].value or "")
                        size_value = str(ws[f"{size_mapping.excel_column}{offset}"].value or "")
                        final_title = self.validation_service.build_child_title(base_title, color_value, size_value)
                        ws[f"{title_mapping.excel_column}{offset}"] = final_title
            wb.save(output_path)
        finally:
            safe_close_workbook(wb)
