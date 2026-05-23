from app.services.term_matcher import TermMatcher
from app.services.validation_service import ValidationService


def test_export_is_blocked_when_prohibited_term_is_detected():
    matcher = TermMatcher(["harry potter"])
    service = ValidationService()
    result = service.validate_export_payload(
        rows=[
            {
                "link_index": 1,
                "role": "parent",
                "fields": {"item_name": "clean title", "product_description": "clean copy"},
            },
            {
                "link_index": 2,
                "role": "child",
                "fields": {"item_name": "harry potter shirt", "product_description": "clean copy"},
            },
        ],
        selected_fields=["item_name", "product_description"],
        matcher=matcher,
        length_rules={
            "parent_title_max": 200,
            "child_title_max": 200,
            "product_description_max": 2000,
            "bullet_max": 255,
            "st_keyword_max": 250,
        },
        child_dependencies={2: {"color": "Black", "size": "L"}},
    )
    assert result["status"] == "blocked"
    assert result["errors"][0]["field"] == "item_name"
    assert result["errors"][0]["code"] == "prohibited_term_detected"


def test_export_is_blocked_when_child_dependencies_are_missing():
    matcher = TermMatcher([])
    service = ValidationService()
    result = service.validate_export_payload(
        rows=[{"link_index": 1, "role": "child", "fields": {"item_name": "Base Title"}}],
        selected_fields=["item_name"],
        matcher=matcher,
        length_rules={
            "parent_title_max": 200,
            "child_title_max": 200,
            "product_description_max": 2000,
            "bullet_max": 255,
            "st_keyword_max": 250,
        },
        child_dependencies={1: {"color": "", "size": "L"}},
    )
    assert result["status"] == "blocked"
    assert result["errors"][0]["code"] == "child_title_dependency_missing"
