from app.services.validation_service import ValidationService


def test_child_title_uses_processed_length():
    service = ValidationService()
    errors = service.validate_title(
        role="child",
        title_value="Base Title",
        color_value="Black",
        size_value="XL",
        parent_limit=120,
        child_limit=15,
    )
    assert errors[0]["code"] == "title_too_long"


def test_missing_child_title_dependency_is_reported():
    service = ValidationService()
    errors = service.validate_title(
        role="child",
        title_value="Base Title",
        color_value="",
        size_value="XL",
        parent_limit=120,
        child_limit=200,
    )
    assert errors[0]["code"] == "child_title_dependency_missing"
