from pathlib import Path

from fastapi.testclient import TestClient

from app.config import SCHEMES_DIR, SETTINGS_DIR
from app.domain.models import ColumnMapping, ColumnRole, LengthRules, SiteSettings
from app.main import create_app
from app.services.fill_scheme_service import FillSchemeService
from app.services.site_settings_service import SiteSettingsService
from tests.helpers import create_sample_template


def setup_de_site_and_scheme():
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
    FillSchemeService(SCHEMES_DIR).save("DE", "content", ["item_name", "bullet_point1", "product_description"])


def test_homepage_shows_start_task_form():
    setup_de_site_and_scheme()
    client = TestClient(create_app())
    response = client.get("/")
    assert response.status_code == 200
    assert "开始新任务" in response.text
    assert "site_code" in response.text
    assert "template_file" in response.text
    assert "scheme_name" in response.text
    assert "网页填写" in response.text
    assert "信息表填写" in response.text


def test_home_flow_can_start_browser_fill_with_saved_scheme(tmp_path: Path):
    setup_de_site_and_scheme()
    template_path = create_sample_template(tmp_path / "home_browser.xlsm")
    client = TestClient(create_app())

    with template_path.open("rb") as handle:
        response = client.post(
            "/start-task",
            data={
                "site_code": "DE",
                "scheme_name": "content",
                "flow_type": "browser",
            },
            files={"template_file": ("home_browser.xlsm", handle, "application/vnd.ms-excel.sheet.macroEnabled.12")},
        )

    assert response.status_code == 200
    assert "Browser Fill" in response.text
    assert "item_name" in response.text
    assert "bullet_point1" in response.text
    assert "product_description" in response.text


def test_home_flow_can_start_excel_export_with_manual_fields(tmp_path: Path):
    setup_de_site_and_scheme()
    template_path = create_sample_template(tmp_path / "home_excel.xlsm")
    client = TestClient(create_app())

    with template_path.open("rb") as handle:
        response = client.post(
            "/start-task",
            data={
                "site_code": "DE",
                "flow_type": "excel",
                "selected_fields": ["item_name", "generic_keywords"],
            },
            files={"template_file": ("home_excel.xlsm", handle, "application/vnd.ms-excel.sheet.macroEnabled.12")},
        )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
