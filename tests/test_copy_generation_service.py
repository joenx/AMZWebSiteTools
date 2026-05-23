from app.services.copy_generation_service import (
    BulletGenerationConfig,
    CopyGenerationService,
    KeywordGenerationConfig,
    TitleGenerationConfig,
)


def test_title_generation_filters_prohibited_terms_and_respects_length():
    service = CopyGenerationService()
    result = service.generate_titles(
        modules=[
            ["summer", "winter"],
            ["shirt", "harry potter"],
            ["cotton"],
        ],
        config=TitleGenerationConfig(max_chars=20, count=5),
        prohibited_terms={"harry potter"},
    )
    assert result.generated
    assert all("harry potter" not in title.lower() for title in result.generated)
    assert all(len(title) <= 20 for title in result.generated)
    assert "harry potter" in result.violations_found


def test_bullet_generation_builds_unique_groups():
    service = CopyGenerationService()
    result = service.generate_bullet_groups(
        pools=[
            ["bullet a1", "bullet a2"],
            ["bullet b1", "bullet b2"],
            ["bullet c1", "bullet c2"],
            ["bullet d1", "bullet d2"],
            ["bullet e1", "bullet e2"],
        ],
        config=BulletGenerationConfig(max_chars=40, count=3),
        prohibited_terms=set(),
    )
    assert len(result.generated) == 3
    assert all(len(group) == 5 for group in result.generated)
    assert all(len(set(group)) == 5 for group in result.generated)


def test_keyword_generation_collapses_duplicates_and_filters_prohibited():
    service = CopyGenerationService()
    result = service.generate_keyword_lines(
        pool_text="nike nike shoes casual men women",
        config=KeywordGenerationConfig(max_chars=30, count=3),
        prohibited_terms={"nike"},
    )
    assert result.generated
    assert all("nike" not in line.lower() for line in result.generated)
    assert "nike" in result.violations_found
