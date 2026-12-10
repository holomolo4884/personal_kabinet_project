"""Интеграционные тесты fetch с мокнутым HTTP."""

import httpx
import pytest
import respx
from httpx import Response

from app.clients.rss import fetch_feed


@pytest.mark.asyncio
async def test_fetch_parses_valid_feed():
    """Клиент парсит валидный RSS."""
    rss_xml = """<?xml version="1.0"?>
    <rss version="2.0">
      <channel>
        <title>Test Feed</title>
        <item>
          <title>Test Article</title>
          <link>http://example.com/article</link>
          <description>Test summary</description>
          <pubDate>Wed, 10 Dec 2026 12:00:00 GMT</pubDate>
        </item>
      </channel>
    </rss>"""

    with respx.mock:
        respx.get("http://example.com/rss").mock(return_value=Response(200, text=rss_xml))
        async with httpx.AsyncClient() as client:
            result = await fetch_feed(
                client,
                source_id="test",
                url="http://example.com/rss",
                lang="ru",
                tags=["tech"],
            )

    assert result.status == "ok"
    assert len(result.articles) == 1
    assert result.articles[0].title == "Test Article"
    assert result.articles[0].url == "http://example.com/article"


@pytest.mark.asyncio
async def test_fetch_handles_http_error():
    """Клиент обрабатывает HTTP-ошибки."""
    with respx.mock:
        respx.get("http://example.com/rss").mock(return_value=Response(500))
        async with httpx.AsyncClient() as client:
            result = await fetch_feed(
                client,
                source_id="test",
                url="http://example.com/rss",
                lang="ru",
                tags=[],
            )

    assert result.status == "http_error"
    assert len(result.articles) == 0


@pytest.mark.asyncio
async def test_fetch_handles_timeout():
    """Клиент обрабатывает таймауты."""
    with respx.mock:
        respx.get("http://example.com/rss").mock(side_effect=httpx.TimeoutException("timeout"))
        async with httpx.AsyncClient() as client:
            result = await fetch_feed(
                client,
                source_id="test",
                url="http://example.com/rss",
                lang="ru",
                tags=[],
            )

    assert result.status == "timeout"
    assert len(result.articles) == 0
