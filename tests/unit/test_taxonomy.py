import pytest

from app.domain.errors import InterestError
from app.domain.taxonomy import MAX_INTERESTS, topics, validate_interests


def test_taxonomy_loads() -> None:
    catalog = topics()
    assert len(catalog) == 12
    assert catalog["space"]["label"] == "Космос"
    assert "ракет" in catalog["space"]["keywords"]


def test_keywords_are_normalized() -> None:
    for topic in topics().values():
        assert topic["keywords"], topic["key"]
        for stem in topic["keywords"]:
            assert stem == stem.strip().lower()


def test_validate_normalizes_and_dedupes() -> None:
    assert validate_interests([" Space ", "tech", "space"]) == ["space", "tech"]


def test_validate_rejects_unknown() -> None:
    with pytest.raises(InterestError) as exc:
        validate_interests(["криптовалюты"])
    assert exc.value.code == "interest_invalid"


def test_validate_caps_count() -> None:
    with pytest.raises(InterestError):
        validate_interests(list(topics())[: MAX_INTERESTS + 1])


def test_empty_selection_allowed() -> None:
    assert validate_interests([]) == []
