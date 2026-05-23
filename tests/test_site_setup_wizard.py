from fastapi.testclient import TestClient

from app.main import create_app
from tests.helpers import create_sample_template


def test_site_setup_upload_scans_sheet_names_and_columns(tmp_path):
    client = TestClient(create_app())
    template_path = create_sample_template(tmp_path / "wizard_template.xlsm")
    with template_path.open("rb") as handle:
        response = client.post(
            "/settings/scan",
            data={"site_code": "DE"},
            files={"template_file": ("wizard_template.xlsm", handle, "application/vnd.ms-excel.sheet.macroEnabled.12")},
        )

    assert response.status_code == 200
    assert "Scan Template for Site Setup" in response.text
    assert "Vorlage" in response.text
    assert "Produkttyp" in response.text
    assert "feed_product_type" in response.text
    assert "item_sku" in response.text
    assert "parent_child" in response.text


def test_site_setup_scan_page_includes_fixed_mapping_selectors(tmp_path):
    client = TestClient(create_app())
    template_path = create_sample_template(tmp_path / "wizard_mapping.xlsm")
    with template_path.open("rb") as handle:
        response = client.post(
            "/settings/scan",
            data={"site_code": "DE"},
            files={"template_file": ("wizard_mapping.xlsm", handle, "application/vnd.ms-excel.sheet.macroEnabled.12")},
    )

    assert response.status_code == 200
    assert "SKU列" in response.text
    assert "父子体列" in response.text
    assert "父体SKU列" in response.text
    assert "标题列" in response.text
    assert "颜色列" in response.text
    assert "尺码列" in response.text


def test_site_setup_scan_page_wraps_columns_in_scroll_region(tmp_path):
    client = TestClient(create_app())
    template_path = create_sample_template(tmp_path / "wizard_scroll.xlsm")
    with template_path.open("rb") as handle:
        response = client.post(
            "/settings/scan",
            data={"site_code": "DE"},
            files={"template_file": ("wizard_scroll.xlsm", handle, "application/vnd.ms-excel.sheet.macroEnabled.12")},
        )

    assert response.status_code == 200
    assert 'class="scan-region"' in response.text
