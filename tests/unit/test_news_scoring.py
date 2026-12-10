"""Юнит-тесты ранжирования новостей."""

from datetime import UTC, datetime, timedelta

from app.models import Article
from app.services.news import _score_article


def test_score_freshness():
    """Свежая статья получает бонус."""
    now = datetime.now(UTC)
    fresh = Article(
        id=1,
        title="Test",
        summary="",
        url="http://example.com",
        source_id="test",
        published_at=now,
        tags=[],
        url_hash="hash1",
        matched={},
        fetched_at=now,
    )
    old = Article(
        id=2,
        title="Test",
        summary="",
        url="http://example.com",
        source_id="test",
        published_at=now - timedelta(days=30),
        tags=[],
        url_hash="hash2",
        matched={},
        fetched_at=now,
    )

    fresh_score, _ = _score_article(fresh, set(), now)
    old_score, _ = _score_article(old, set(), now)

    assert fresh_score > old_score


def test_score_interest_match():
    """Статья с совпадающим тегом получает бонус."""
    now = datetime.now(UTC)
    article = Article(
        id=1,
        title="Test",
        summary="",
        url="http://example.com",
        source_id="test",
        published_at=now,
        tags=["python"],
        url_hash="hash1",
        matched={},
        fetched_at=now,
    )

    with_match, _ = _score_article(article, {"python"}, now)
    without_match, _ = _score_article(article, {"javascript"}, now)

    assert with_match > without_match


def test_score_deterministic():
    """Одни и те же входные данные дают один и тот же результат."""
    now = datetime.now(UTC)
    article = Article(
        id=1,
        title="Test",
        summary="",
        url="http://example.com",
        source_id="test",
        published_at=now,
        tags=["python", "web"],
        url_hash="hash1",
        matched={},
        fetched_at=now,
    )
    interests = {"python", "ai"}

    score1, reasons1 = _score_article(article, interests, now)
    score2, reasons2 = _score_article(article, interests, now)

    assert score1 == score2
    assert reasons1 == reasons2


def test_reasons_explain_choices():
    """Причины объясняют, почему статья выбрана."""
    now = datetime.now(UTC)
    article = Article(
        id=1,
        title="Test",
        summary="",
        url="http://example.com",
        source_id="test",
        published_at=now,
        tags=["python"],
        url_hash="hash1",
        matched={},
        fetched_at=now,
    )

    score, reasons = _score_article(article, {"python"}, now)

    assert len(reasons) > 0
    assert any("python" in r.lower() for r in reasons)


def test_score_deltas_influence():
    """Обученные дельты влияют на финальный скор."""
    now = datetime.now(UTC)
    article = Article(
        id=1,
        title="Test",
        summary="",
        url="http://example.com",
        source_id="test",
        published_at=now,
        tags=["python"],
        url_hash="hash1",
        matched={},
        fetched_at=now,
    )
    
    interests = {"python"}
    
    score_no_delta, _ = _score_article(article, interests, now, deltas={})
    score_with_pos_delta, _ = _score_article(article, interests, now, deltas={"python": 0.5})
    score_with_neg_delta, _ = _score_article(article, interests, now, deltas={"python": -0.5})
    
    assert score_with_pos_delta > score_no_delta
    assert score_with_neg_delta < score_no_delta
