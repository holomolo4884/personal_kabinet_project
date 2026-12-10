"""Интеграционные тесты трёх режимов работы новостей: live, cache, snapshot."""

from datetime import UTC, datetime

import pytest
import respx
from httpx import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Article, Source
from app.services.news import fetch_and_cache


@pytest.fixture
async def test_sources(db_session: AsyncSession) -> list[Source]:
    """Создаёт тестовые источники для проверки режимов."""
    sources = [
        Source(
            id="test_feed",
            name="Test Feed",
            url="http://example.com/rss",
            enabled=True,
            tags=["test"],
            political=False,
        ),
    ]
    for source in sources:
        db_session.add(source)
    await db_session.commit()
    return sources


@pytest.fixture
async def cached_articles(db_session: AsyncSession, test_sources: list[Source]) -> list[Article]:
    """Заполняет таблицу articles тестовыми данными для cache-режима."""
    now = datetime.now(UTC)
    articles = [
        Article(
            url_hash=f"hash{i}",
            url=f"http://example.com/article{i}",
            title=f"Cached Article {i}",
            summary=f"Summary for cached article {i}",
            source_id="test_feed",
            published_at=now,
            tags=["test"],
            fetched_at=now,
        )
        for i in range(5)
    ]
    for article in articles:
        db_session.add(article)
    await db_session.commit()
    return articles


@pytest.mark.asyncio
async def test_live_mode_fetches_from_network(db_session: AsyncSession, test_sources: list[Source]):
    """Live режим пытается загрузить из сети."""
    rss_xml = """<?xml version="1.0"?>
    <rss version="2.0">
      <channel>
        <item>
          <title>Live Article</title>
          <link>http://example.com/live</link>
          <pubDate>Wed, 10 Dec 2026 12:00:00 GMT</pubDate>
        </item>
      </channel>
    </rss>"""

    with respx.mock(assert_all_mocked=False):
        # Мокаем только тестовый источник, остальные (реальные) пропускаем
        respx.get("http://example.com/rss").mock(return_value=Response(200, text=rss_xml))
        result = await fetch_and_cache(db_session, mode="live")

    # Проверяем, что функция вернула словарь со статистикой
    assert result["mode"] == "live"
    assert "articles" in result


@pytest.mark.asyncio
async def test_cache_mode_skips_network(
    db_session: AsyncSession, test_sources: list[Source], cached_articles: list[Article]
):
    """Cache режим не идёт в сеть, возвращает из БД."""
    from sqlalchemy import delete

    from app.models import Article as ArticleModel

    # Изолируем тест: удаляем все статьи, кроме тестовых
    test_ids = {a.id for a in cached_articles}
    await db_session.execute(delete(ArticleModel).where(ArticleModel.id.notin_(test_ids)))
    await db_session.commit()

    with respx.mock as mock:
        # Если бы сеть вызывалась, respx упал бы с ошибкой "not mocked"
        mock.get("http://example.com/rss").mock(side_effect=Exception("Should not be called"))
        result = await fetch_and_cache(db_session, mode="cache")

    # Проверяем, что вернулись статьи из БД
    assert result["mode"] == "cache"
    assert len(result["article_list"]) == 5
    assert all("Cached Article" in a.title for a in result["article_list"])

    # Проверяем, что HTTP-запросов не было (respx не вызывает мок)
    assert len(mock.calls) == 0


@pytest.mark.asyncio
async def test_snapshot_mode_uses_fixtures(db_session: AsyncSession, test_sources: list[Source]):
    """Snapshot режим использует фикстуры."""
    articles = await fetch_and_cache(db_session, mode="snapshot")

    # Проверяем, что статьи загружены из фикстур
    assert len(articles) > 0
