from fastapi.testclient import TestClient

from app.main import create_app


def test_site_settings_can_be_saved_from_form():
    client = TestClient(create_app())
    response = client.post(
        "/settings/save",
        data={
            "site_code": "US",
            "worksheet_name": "Template",
            "sku_column": "B",
            "sku_display_name": "Seller SKU",
            "sku_field_name": "item_sku",
            "parent_child_column": "C",
            "parent_child_display_name": "Parent Child",
            "parent_child_field_name": "parent_child",
            "parent_sku_column": "D",
            "parent_sku_display_name": "Parent SKU",
            "parent_sku_field_name": "parent_sku",
            "title_column": "E",
            "title_display_name": "Title",
            "title_field_name": "item_name",
            "color_column": "F",
            "color_display_name": "Color",
            "color_field_name": "color_name",
            "size_column": "G",
            "size_display_name": "Size",
            "size_field_name": "size_name",
            "bullet_column": "H",
            "bullet_display_name": "Bullet 1",
            "bullet_field_name": "bullet_point1",
            "description_column": "I",
            "description_display_name": "Description",
            "description_field_name": "product_description",
            "st_keyword_column": "J",
            "st_keyword_display_name": "Search Terms",
            "st_keyword_field_name": "generic_keywords",
            "parent_title_max": "120",
            "child_title_max": "200",
            "bullet_max": "255",
            "description_max": "2000",
            "st_keyword_max": "250",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "US" in response.text
    assert "Template" in response.text


def test_browser_fill_page_shows_batch_input_area(tmp_path):
    from app.config import SETTINGS_DIR
    from app.domain.models import ColumnMapping, ColumnRole, LengthRules, SiteSettings
    from app.services.site_settings_service import SiteSettingsService
    from tests.helpers import create_sample_template

    SiteSettingsService(SETTINGS_DIR).save(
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
    template_path = create_sample_template(tmp_path / "ui_template.xlsm")
    client = TestClient(create_app())
    with template_path.open("rb") as handle:
        response = client.post(
            "/fill/browser",
            data={"site_code": "DE", "selected_fields": ["item_name"]},
            files={"template_file": ("ui_template.xlsm", handle, "application/vnd.ms-excel.sheet.macroEnabled.12")},
        )
    assert response.status_code == 200
    assert "批量粘贴" in response.text
    assert "item_name__bulk" in response.text
