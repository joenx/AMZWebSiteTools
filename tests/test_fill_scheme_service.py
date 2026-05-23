from pathlib import Path

from app.services.fill_scheme_service import FillSchemeService


def test_save_and_load_fill_scheme(tmp_path: Path):
    service = FillSchemeService(tmp_path)
    service.save("DE", "content", ["item_name", "bullet_point1", "product_description"])
    loaded = service.load("DE", "content")
    assert loaded.site_code == "DE"
    assert loaded.name == "content"
    assert loaded.selected_fields == ["item_name", "bullet_point1", "product_description"]
