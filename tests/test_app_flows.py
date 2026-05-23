from pathlib import Path

from fastapi.testclient import TestClient

from app.config import SETTINGS_DIR, TERMS_DIR
from app.domain.models import ColumnMapping, ColumnRole, LengthRules, SiteSettings
from app.main import create_app
from app.services.prohibited_terms_service import ProhibitedTermsService
from app.services.site_settings_service import SiteSettingsService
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


def test_settings_page_lists_saved_sites():
    setup_de_site()
    client = TestClient(create_app())
    response = client.get("/settings")
    assert response.status_code == 200
    assert "DE" in response.text


def test_browser_fill_page_renders_selected_field_sections(tmp_path: Path):
    setup_de_site()
    template_path = create_sample_template(tmp_path / "browser_fill.xlsm")
    client = TestClient(create_app())
    with template_path.open("rb") as handle:
        response = client.post(
            "/fill/browser",
            data={"site_code": "DE", "selected_fields": ["item_name", "bullet_point1"]},
            files={"template_file": ("browser_fill.xlsm", handle, "application/vnd.ms-excel.sheet.macroEnabled.12")},
    )
    assert response.status_code == 200
    assert "item_name" in response.text
    assert "bullet_point1" in response.text
    assert "链接 1" in response.text
    assert "链接 3" in response.text


def test_keyword_cleaner_detects_prohibited_rows():
    setup_de_site()
    ProhibitedTermsService(TERMS_DIR).replace_terms("DE", ["harry potter", "nike"])
    client = TestClient(create_app())
    response = client.post(
        "/keyword-cleaner/detect",
        data={
            "site_code": "DE",
            "keywords": "harry potter shirt\nclean keyword\nnike tshirt",
            "ignored_terms": [],
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["matched_terms"] == ["harry potter", "nike"]
    assert len(data["matched_rows"]) == 2
