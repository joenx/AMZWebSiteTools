from dataclasses import dataclass
import random


@dataclass
class TitleGenerationConfig:
    max_chars: int
    count: int


@dataclass
class BulletGenerationConfig:
    max_chars: int
    count: int


@dataclass
class KeywordGenerationConfig:
    max_chars: int
    count: int


@dataclass
class GenerationResult:
    generated: list
    violations_found: list[str]


class CopyGenerationService:
    @staticmethod
    def _filter_lines(lines: list[str], prohibited_terms: set[str]) -> tuple[list[str], set[str]]:
        kept = []
        violations = set()
        for line in lines:
            lower = line.lower()
            hits = [term for term in prohibited_terms if term.lower() in lower]
            if hits:
                violations.update(hits)
                continue
            kept.append(line)
        return kept, violations

    @staticmethod
    def _truncate_at_word(value: str, max_chars: int) -> str:
        if len(value) <= max_chars:
            return value
        cut = value[:max_chars]
        if " " in cut:
            return cut[: cut.rfind(" ")]
        return cut

    @staticmethod
    def _collapse_consecutive(value: str) -> str:
        words = value.split()
        out = []
        for word in words:
            if not out or out[-1].lower() != word.lower():
                out.append(word)
        return " ".join(out)

    def generate_titles(
        self,
        modules: list[list[str]],
        config: TitleGenerationConfig,
        prohibited_terms: set[str],
    ) -> GenerationResult:
        filtered_modules = []
        violations = set()
        for module in modules:
            kept, found = self._filter_lines(module, prohibited_terms)
            violations.update(found)
            filtered_modules.append(kept)

        generated = []
        for _ in range(config.count):
            parts = []
            for module in filtered_modules:
                if not module:
                    continue
                parts.append(random.choice(module))
            if not parts:
                continue
            title = " ".join(parts).title()
            title = self._truncate_at_word(title, config.max_chars)
            generated.append(title)
        return GenerationResult(generated=generated, violations_found=sorted(violations))

    def generate_titles_with_order(
        self,
        modules: list[dict],
        config: TitleGenerationConfig,
        prohibited_terms: set[str],
    ) -> GenerationResult:
        ordered = sorted(modules, key=lambda item: int(item.get("order", 9999)))
        return self.generate_titles(
            modules=[item["lines"] for item in ordered],
            config=config,
            prohibited_terms=prohibited_terms,
        )

    def generate_bullet_groups(
        self,
        pools: list[list[str]],
        config: BulletGenerationConfig,
        prohibited_terms: set[str],
    ) -> GenerationResult:
        filtered_pools = []
        violations = set()
        for pool in pools:
            kept, found = self._filter_lines(pool, prohibited_terms)
            violations.update(found)
            filtered_pools.append(kept)

        groups = []
        for _ in range(config.count):
            group = []
            for pool in filtered_pools:
                if not pool:
                    break
                line = self._truncate_at_word(random.choice(pool), config.max_chars)
                group.append(line)
            if len(group) == 5 and len(set(group)) == 5:
                groups.append(group)
        return GenerationResult(generated=groups, violations_found=sorted(violations))

    def generate_keyword_lines(
        self,
        pool_text: str,
        config: KeywordGenerationConfig,
        prohibited_terms: set[str],
    ) -> GenerationResult:
        words = [word.strip() for word in pool_text.replace(",", " ").split() if word.strip()]
        kept, violations = self._filter_lines(words, prohibited_terms)
        unique_words = []
        seen = set()
        for word in kept:
            key = word.lower()
            if key not in seen:
                seen.add(key)
                unique_words.append(word)

        lines = []
        for _ in range(config.count):
            if not unique_words:
                break
            chosen = [random.choice(unique_words) for _ in range(min(len(unique_words), 10))]
            line = self._collapse_consecutive(" ".join(chosen))
            line = self._truncate_at_word(line, config.max_chars)
            lines.append(line)
        return GenerationResult(generated=lines, violations_found=sorted(violations))
