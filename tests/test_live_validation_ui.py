from pathlib import Path

from fastapi.testclient import TestClient

from app.config import SETTINGS_DIR, TERMS_DIR
from app.domain.models import ColumnMapping, ColumnRole, LengthRules, SiteSettings
from app.main import create_app
from app.services.prohibited_terms_service import ProhibitedTermsService
from app.services.site_settings_service import SiteSettingsService
from tests.helpers import create_sample_template


def setup_site_for_live_validation():
    SiteSettingsService(SETTINGS_DIR).save(
        SiteSettings(
            site_code="DE",
            worksheet_name="Vorlage",
            column_mappings=[
                ColumnMapping(role=ColumnRole.SKU, excel_column="B", display_name="Verkäufer-SKU", field_name="item_sku"),
                ColumnMapping(role=ColumnRole.PARENT_CHILD, excel_column="C", display_name="Variantenbestandteil", field_name="parent_child"),
                ColumnMapping(role=ColumnRole.PARENT_SKU, excel_column="D", display_name="SKU des übergeordneten Produkts", field_name="parent_sku"),
                ColumnMapping(role=ColumnRole.TITLE, excel_column="E", display_name="标题", field_name="item_name"),
                ColumnMapping(role=ColumnRole.COLOR, excel_column="F", display_name="颜色", field_name="color_name"),
                ColumnMapping(role=ColumnRole.SIZE, excel_column="G", display_name="尺码", field_name="size_name"),
                ColumnMapping(role=ColumnRole.BULLET, excel_column="H", display_name="五点1", field_name="bullet_point1"),
                ColumnMapping(role=ColumnRole.DESCRIPTION, excel_column="I", display_name="商品描述", field_name="product_description"),
                ColumnMapping(role=ColumnRole.ST_KEYWORD, excel_column="J", display_name="ST关键词", field_name="generic_keywords"),
            ],
            length_rules=LengthRules(
                parent_title_max=10,
                child_title_max=12,
                bullet_max=255,
                description_max=2000,
                st_keyword_max=250,
            ),
            prohibited_terms=[],
        )
    )
    ProhibitedTermsService(TERMS_DIR).replace_terms("DE", ["harry potter"])


def test_browser_fill_page_includes_live_validation_payload(tmp_path: Path):
    setup_site_for_live_validation()
    template_path = create_sample_template(tmp_path / "live_validation.xlsm")
    client = TestClient(create_app())
    with template_path.open("rb") as handle:
        response = client.post(
            "/fill/browser",
            data={"site_code": "DE", "selected_fields": ["item_name"]},
            files={"template_file": ("live_validation.xlsm", handle, "application/vnd.ms-excel.sheet.macroEnabled.12")},
        )
    assert response.status_code == 200
    assert "browser-validation-data" in response.text
    assert "harry potter" in response.text
    assert "child_title_max" in response.text


def test_keyword_cleaner_page_uses_two_column_result_layout():
    client = TestClient(create_app())
    response = client.get("/keyword-cleaner")
    assert response.status_code == 200
    assert 'class="result-grid"' in response.text
    assert "命中违规词" in response.text
    assert "剩余关键词" in response.text
