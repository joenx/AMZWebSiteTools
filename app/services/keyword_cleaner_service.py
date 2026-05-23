class KeywordCleanerService:
    def detect(self, lines: list[str], matcher, ignored_terms: set[str] | None = None) -> dict:
        ignored_terms = {term.lower() for term in (ignored_terms or set())}
        rows = []
        matched_terms = set()
        for line in lines:
            hits = [term for term in matcher.find_matches(line) if term.lower() not in ignored_terms]
            if hits:
                rows.append({"keyword": line, "matched_terms": hits})
                matched_terms.update(hits)
        return {"matched_terms": sorted(matched_terms), "matched_rows": rows}

    def deduplicate(self, lines: list[str]) -> list[str]:
        results: list[str] = []
        seen: set[str] = set()
        for line in lines:
            clean = line.strip()
            if not clean:
                continue
            key = clean.lower()
            if key in seen:
                continue
            seen.add(key)
            results.append(clean)
        return results

    def remove_matched_rows(self, lines: list[str], matched_rows: list[dict]) -> list[str]:
        blocked = {row["keyword"] for row in matched_rows}
        return [line for line in lines if line not in blocked]
