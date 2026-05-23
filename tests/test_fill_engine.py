from pathlib import Path

from openpyxl import load_workbook

from app.domain.models import ColumnMapping, ColumnRole, LengthRules, SiteSettings
from app.services.fill_engine import FillEngine
from app.services.workbook_utils import safe_close_workbook
from tests.helpers import create_sample_template


def test_fill_engine_writes_parent_and_child_titles(tmp_path: Path):
    template_path = create_sample_template(tmp_path / "source.xlsm")
    output_path = tmp_path / "result.xlsm"
    settings = SiteSettings(
        site_code="DE",
        worksheet_name="Vorlage",
        column_mappings=[
            ColumnMapping(role=ColumnRole.SKU, excel_column="B", display_name="Verkäufer-SKU", field_name="item_sku"),
            ColumnMapping(role=ColumnRole.PARENT_CHILD, excel_column="C", display_name="Variantenbestandteil", field_name="parent_child"),
            ColumnMapping(role=ColumnRole.PARENT_SKU, excel_column="D", display_name="SKU des übergeordneten Produkts", field_name="parent_sku"),
            ColumnMapping(role=ColumnRole.TITLE, excel_column="E", display_name="Produktname", field_name="item_name"),
            ColumnMapping(role=ColumnRole.COLOR, excel_column="F", display_name="Farbe", field_name="color_name"),
            ColumnMapping(role=ColumnRole.SIZE, excel_column="G", display_name="Größe", field_name="size_name"),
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

    FillEngine().apply_fill(
        source_path=template_path,
        output_path=output_path,
        settings=settings,
        selected_fields=["item_name"],
        filled_rows=[
            {"item_name": "Parent New"},
            {"item_name": "Child New"},
            {"item_name": "Child New 2"},
        ],
    )

    wb = load_workbook(output_path, keep_vba=True)
    ws = wb["Vorlage"]
    assert ws["E4"].value == "Parent New"
    assert ws["E5"].value == "Child New(Black,L)"
    assert ws["E6"].value == "Child New 2(Blue,XL)"
    safe_close_workbook(wb)


def test_fill_engine_writes_into_copy_not_source(tmp_path: Path):
    template_path = create_sample_template(tmp_path / "original.xlsm")
    output_path = tmp_path / "copy.xlsm"
    settings = SiteSettings(
        site_code="DE",
        worksheet_name="Vorlage",
        column_mappings=[
            ColumnMapping(role=ColumnRole.SKU, excel_column="B", display_name="Verkäufer-SKU", field_name="item_sku"),
            ColumnMapping(role=ColumnRole.PARENT_CHILD, excel_column="C", display_name="Variantenbestandteil", field_name="parent_child"),
            ColumnMapping(role=ColumnRole.PARENT_SKU, excel_column="D", display_name="SKU des übergeordneten Produkts", field_name="parent_sku"),
            ColumnMapping(role=ColumnRole.TITLE, excel_column="E", display_name="Produktname", field_name="item_name"),
            ColumnMapping(role=ColumnRole.COLOR, excel_column="F", display_name="Farbe", field_name="color_name"),
            ColumnMapping(role=ColumnRole.SIZE, excel_column="G", display_name="Größe", field_name="size_name"),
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

    FillEngine().apply_fill(
        source_path=template_path,
        output_path=output_path,
        settings=settings,
        selected_fields=["item_name"],
        filled_rows=[
            {"item_name": "Changed Parent"},
            {"item_name": "Changed Child"},
            {"item_name": "Changed Child 2"},
        ],
    )

    source_wb = load_workbook(template_path, keep_vba=True)
    output_wb = load_workbook(output_path, keep_vba=True)
    assert source_wb["Vorlage"]["E4"].value == "Base Parent Title"
    assert output_wb["Vorlage"]["E4"].value == "Changed Parent"
    safe_close_workbook(source_wb)
    safe_close_workbook(output_wb)
