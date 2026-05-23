from app.services.template_scan_service import TemplateScanService
from tests.helpers import create_sample_template


def test_scan_lists_sheet_names_and_headers(tmp_path):
    template_path = create_sample_template(tmp_path / "sample_template.xlsm")
    service = TemplateScanService()
    result = service.scan(template_path, worksheet_name="Vorlage")
    assert "Vorlage" in result.sheet_names
    assert result.data_start_row == 4
    assert result.columns[0].display_name == "Produkttyp"
    assert result.columns[0].field_name == "feed_product_type"
