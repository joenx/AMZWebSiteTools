from app.services.keyword_cleaner_service import KeywordCleanerService
from app.services.term_matcher import TermMatcher


def test_keyword_cleaner_reports_row_once_with_multiple_hits():
    service = KeywordCleanerService()
    matcher = TermMatcher(["harry potter", "nike"])
    result = service.detect(
        ["harry potter nike shirt", "clean keyword"],
        matcher,
    )
    assert result["matched_terms"] == ["harry potter", "nike"]
    assert len(result["matched_rows"]) == 1
    assert result["matched_rows"][0]["matched_terms"] == ["harry potter", "nike"]


def test_keyword_cleaner_deduplicates_manually():
    service = KeywordCleanerService()
    result = service.deduplicate([" Nike Shirt ", "nike shirt", "A-B", "A B"])
    assert result == ["Nike Shirt", "A-B", "A B"]


def test_keyword_cleaner_deletes_whole_matching_rows_after_ignore():
    service = KeywordCleanerService()
    matcher = TermMatcher(["harry potter", "nike"])
    result = service.detect(
        ["harry potter shirt", "nike tee", "plain pants"],
        matcher,
        {"nike"},
    )
    cleaned = service.remove_matched_rows(
        ["harry potter shirt", "nike tee", "plain pants"],
        result["matched_rows"],
    )
    assert cleaned == ["nike tee", "plain pants"]
