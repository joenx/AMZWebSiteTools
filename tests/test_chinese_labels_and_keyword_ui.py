from pathlib import Path

from fastapi.testclient import TestClient

from app.config import SCHEMES_DIR, SETTINGS_DIR, TERMS_DIR
from app.domain.models import ColumnMapping, ColumnRole, LengthRules, SiteSettings
from app.main import create_app
from app.services.fill_scheme_service import FillSchemeService
from app.services.prohibited_terms_service import ProhibitedTermsService
from app.services.site_settings_service import SiteSettingsService
from tests.helpers import create_sample_template


def setup_site_and_scheme():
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


def test_homepage_uses_chinese_labels_for_temporary_fields():
    setup_site_and_scheme()
    client = TestClient(create_app())
    response = client.get("/")
    assert response.status_code == 200
    assert "标题" in response.text
    assert "五点1" in response.text
    assert "商品描述" in response.text
    assert "ST关键词" in response.text


def test_browser_fill_uses_chinese_display_names(tmp_path: Path):
    setup_site_and_scheme()
    template_path = create_sample_template(tmp_path / "chinese_labels.xlsm")
    client = TestClient(create_app())
    with template_path.open("rb") as handle:
        response = client.post(
            "/start-task",
            data={"site_code": "DE", "scheme_name": "content", "flow_type": "browser"},
            files={"template_file": ("chinese_labels.xlsm", handle, "application/vnd.ms-excel.sheet.macroEnabled.12")},
        )
    assert response.status_code == 200
    assert "标题" in response.text
    assert "五点1" in response.text
    assert "商品描述" in response.text


def test_keyword_cleaner_page_has_result_area_and_detect_route_works():
    ProhibitedTermsService(TERMS_DIR).replace_terms("DE", ["harry potter"])
    client = TestClient(create_app())
    page = client.get("/keyword-cleaner")
    assert page.status_code == 200
    assert "检测结果" in page.text
    assert "remaining-keywords" in page.text

    response = client.post(
        "/keyword-cleaner/detect",
        data={"site_code": "DE", "keywords": "harry potter shirt\nclean keyword"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["matched_terms"] == ["harry potter"]
