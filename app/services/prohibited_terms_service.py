from pathlib import Path


class ProhibitedTermsService:
    def __init__(self, root: Path):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def replace_terms(self, site_code: str, terms: list[str]) -> None:
        normalized: list[str] = []
        seen: set[str] = set()
        for term in terms:
            clean = term.strip()
            if not clean:
                continue
            key = clean.lower()
            if key in seen:
                continue
            seen.add(key)
            normalized.append(clean)
        (self.root / f"{site_code}.txt").write_text("\n".join(normalized), encoding="utf-8")

    def load_terms(self, site_code: str) -> list[str]:
        path = self.root / f"{site_code}.txt"
        if not path.exists():
            return []
        return [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
