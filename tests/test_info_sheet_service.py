from app.services.info_sheet_service import InfoSheetService


def test_middle_blank_row_pauses_execution():
    service = InfoSheetService()
    result = service.validate_rows(
        [
            {"item_name": "Title 1"},
            {},
            {"item_name": "Title 3"},
        ],
        expected_links=3,
    )
    assert result["status"] == "paused"
    assert result["errors"][0]["code"] == "middle_blank_row_detected"


def test_fewer_rows_than_expected_pauses_execution():
    service = InfoSheetService()
    result = service.validate_rows(
        [
            {"item_name": "Title 1"},
        ],
        expected_links=2,
    )
    assert result["status"] == "paused"
    assert result["errors"][0]["code"] == "filled_rows_less_than_template_links"
