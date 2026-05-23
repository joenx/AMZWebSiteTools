from pathlib import Path

from fastapi.testclient import TestClient
from openpyxl import load_workbook

from app.config import SETTINGS_DIR
from app.domain.models import ColumnMapping, ColumnRole, LengthRules, SiteSettings
from app.main import create_app
from app.services.site_settings_service import SiteSettingsService
from app.services.workbook_utils import safe_close_workbook
from tests.helpers import create_sample_template


def setup_de_site():
    site_service = SiteSettingsService(SETTINGS_DIR)
    site_service.save(
        SiteSettings(
            site_code="DE",
            worksheet_name="Vorlage",
            column_mappings=[
                ColumnMapping(role=ColumnRole.SKU, excel_column="B", display_name="Verkäufer-SKU", field_name="item_sku"),
                ColumnMapping(role=ColumnRole.PARENT_CHILD, excel_column="C", display_name="Variantenbestandteil", field_name="parent_child"),
                ColumnMapping(role=ColumnRole.PARENT_SKU, excel_column="D", display_name="SKU des übergeordneten Produkts", field_name="parent_sku"),
                ColumnMapping(role=ColumnRole.TITLE, excel_column="E", display_name="Produktname", field_name="item_name"),
                ColumnMapping(role=ColumnRole.COLOR, excel_column="F", display_name="Farbe", field_name="color_name"),
                ColumnMapping(role=ColumnRole.SIZE, excel_column="G", display_name="Größe", field_name="size_name"),
                ColumnMapping(role=ColumnRole.BULLET, excel_column="H", display_name="Attribut", field_name="bullet_point1"),
                ColumnMapping(role=ColumnRole.DESCRIPTION, excel_column="I", display_name="Produktbeschreibung", field_name="product_description"),
                ColumnMapping(role=ColumnRole.ST_KEYWORD, excel_column="J", display_name="Allgemeine Schlüsselwörter", field_name="generic_keywords"),
            ],
            length_rules=LengthRules(
                parent_title_max=200,
                child_title_max=200,
                bullet_max=255,
                description_max=2000,
                st_keyword_max=250,
            ),
            prohibited_terms=[],
        )
    )


def test_browser_export_returns_filled_workbook(tmp_path: Path):
    setup_de_site()
    template_path = create_sample_template(tmp_path / "browser_export.xlsm")
    client = TestClient(create_app())

    with template_path.open("rb") as handle:
        start = client.post(
            "/fill/browser",
            data={"site_code": "DE", "selected_fields": ["item_name"]},
            files={"template_file": ("browser_export.xlsm", handle, "application/vnd.ms-excel.sheet.macroEnabled.12")},
        )
    assert start.status_code == 200
    task_id = start.text.split('name="task_id" value="')[1].split('"')[0]

    export = client.post(
        "/fill/browser/export",
        data={
            "task_id": task_id,
            "selected_fields": ["item_name"],
            "item_name__1": "Parent Browser",
            "item_name__2": "Child Browser",
            "item_name__3": "Child Browser 2",
        },
    )
    assert export.status_code == 200
    browser_output = tmp_path / "browser_result.xlsm"
    browser_output.write_bytes(export.content)
    wb = load_workbook(browser_output, keep_vba=True)
    ws = wb["Vorlage"]
    assert ws["E4"].value == "Parent Browser"
    assert ws["E5"].value == "Child Browser(Black,L)"
    safe_close_workbook(wb)


def test_info_sheet_export_and_import_returns_filled_workbook(tmp_path: Path):
    setup_de_site()
    template_path = create_sample_template(tmp_path / "excel_export.xlsm")
    client = TestClient(create_app())

    with template_path.open("rb") as handle:
        info_sheet_response = client.post(
            "/fill/excel/export",
            data={"site_code": "DE", "selected_fields": ["item_name"]},
            files={"template_file": ("excel_export.xlsm", handle, "application/vnd.ms-excel.sheet.macroEnabled.12")},
        )
    assert info_sheet_response.status_code == 200

    info_sheet_buffer = tmp_path / "filled_info_source.xlsx"
    info_sheet_buffer.write_bytes(info_sheet_response.content)
    info_wb = load_workbook(info_sheet_buffer)
    data_ws = info_wb["Information"]
    data_ws["A3"] = "Parent Excel"
    data_ws["A4"] = "Child Excel"
    data_ws["A5"] = "Child Excel 2"
    output = tmp_path / "filled_info.xlsx"
    info_wb.save(output)
    safe_close_workbook(info_wb)

    upload = client.post(
        "/fill/excel/process",
        files={"info_sheet_file": ("filled_info.xlsx", output.read_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert upload.status_code == 200
    result_buffer = tmp_path / "excel_result.xlsm"
    result_buffer.write_bytes(upload.content)
    result_wb = load_workbook(result_buffer, keep_vba=True)
    ws = result_wb["Vorlage"]
    assert ws["E4"].value == "Parent Excel"
    assert ws["E5"].value == "Child Excel(Black,L)"
    safe_close_workbook(result_wb)
