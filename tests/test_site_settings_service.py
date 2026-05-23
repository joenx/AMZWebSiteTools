from pathlib import Path

from app.domain.models import ColumnMapping, ColumnRole, LengthRules, SiteSettings
from app.services.site_settings_service import SiteSettingsService


def test_save_and_load_site_settings(tmp_path: Path):
    service = SiteSettingsService(tmp_path)
    settings = SiteSettings(
        site_code="DE",
        worksheet_name="Vorlage",
        column_mappings=[
            ColumnMapping(
                role=ColumnRole.SKU,
                excel_column="B",
                display_name="Verkäufer-SKU",
                field_name="item_sku",
            )
        ],
        length_rules=LengthRules(
            parent_title_max=200,
            child_title_max=200,
            bullet_max=255,
            description_max=2000,
            st_keyword_max=250,
        ),
        prohibited_terms=["Nike"],
    )
    service.save(settings)
    loaded = service.load("DE")
    assert loaded.site_code == "DE"
    assert loaded.column_mappings[0].field_name == "item_sku"
    assert loaded.length_rules.parent_title_max == 200
