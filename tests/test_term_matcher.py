from app.services.term_matcher import TermMatcher


def test_phrase_matching_does_not_treat_dash_as_space():
    matcher = TermMatcher(["A B"])
    assert matcher.find_matches("A B") == ["A B"]
    assert matcher.find_matches("A-B") == []
    assert matcher.find_matches("A/B") == []
    assert matcher.find_matches("A,B") == []
    assert matcher.find_matches("A BB") == []


def test_matching_is_case_insensitive():
    matcher = TermMatcher(["harry potter"])
    assert matcher.find_matches("HARRY POTTER shirt") == ["harry potter"]
