import re


class TermMatcher:
    def __init__(self, terms: list[str]):
        cleaned = [term.strip() for term in terms if term and term.strip()]
        self.terms = sorted(dict.fromkeys(cleaned), key=len, reverse=True)

    def find_matches(self, text: str) -> list[str]:
        haystack = (text or "").lower()
        matches: list[str] = []
        for term in self.terms:
            needle = term.lower()
            for match in re.finditer(re.escape(needle), haystack):
                start, end = match.span()
                left_ok = start == 0 or not haystack[start - 1].isalnum()
                right_ok = end == len(haystack) or not haystack[end].isalnum()
                if left_ok and right_ok:
                    matches.append(term)
                    break
        return matches
