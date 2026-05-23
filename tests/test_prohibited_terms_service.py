from pathlib import Path

from app.services.prohibited_terms_service import ProhibitedTermsService


def test_terms_are_normalized_and_saved(tmp_path: Path):
    service = ProhibitedTermsService(tmp_path)
    service.replace_terms("DE", [" Nike ", "harry potter", "nike"])
    loaded = service.load_terms("DE")
    assert loaded == ["Nike", "harry potter"]
