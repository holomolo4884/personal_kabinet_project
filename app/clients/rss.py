"""HTTP-клиент для RSS. Таймауты, ретраи, conditional GET, status per-source.

Не падает на одном сломанном источнике — ловим исключение и возвращаем FeedResult
с ошибкой. Это важно: недоступность ленты = явное состояние в UI, а не 500.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import UTC, datetime

import feedparser
import httpx

from app.domain.news import ParsedArticle, parse_feed_items

LOG = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 10.0
MAX_RETRIES = 2
USER_AGENT = "PersonalCabinet/0.1 (+https://github.com)"


@dataclass(frozen=True, slots=True)
class FeedResult:
    source_id: str
    status: str  # ok | timeout | http_error | parse_error | not_modified
    error: str | None = None
    articles: tuple[ParsedArticle, ...] = ()
    etag: str | None = None
    last_modified: str | None = None
    fetched_at: datetime | None = None


async def fetch_feed(
    client: httpx.AsyncClient,
    source_id: str,
    url: str,
    lang: str,
    tags: list[str],
    *,
    etag: str | None = None,
    last_modified: str | None = None,
) -> FeedResult:
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml",
    }
    if etag:
        headers["If-None-Match"] = etag
    if last_modified:
        headers["If-Modified-Since"] = last_modified

    for attempt in range(MAX_RETRIES):
        try:
            response = await client.get(url, headers=headers, timeout=DEFAULT_TIMEOUT)
        except httpx.TimeoutException:
            if attempt == MAX_RETRIES - 1:
                return FeedResult(source_id=source_id, status="timeout", error="timeout")
            await asyncio.sleep(0.5 * (attempt + 1))
            continue
        except httpx.HTTPError as exc:
            return FeedResult(
                source_id=source_id,
                status="http_error",
                error=f"{type(exc).__name__}: {exc}",
            )

        if response.status_code == 304:
            return FeedResult(source_id=source_id, status="not_modified")
        if response.status_code >= 400:
            return FeedResult(
                source_id=source_id,
                status="http_error",
                error=f"HTTP {response.status_code}",
            )

        parsed = feedparser.parse(response.text)
        if parsed.bozo and not parsed.entries:
            return FeedResult(
                source_id=source_id,
                status="parse_error",
                error=str(parsed.bozo_exception) if parsed.bozo_exception else "bozo",
            )

        articles = parse_feed_items(parsed.entries, source_id, lang, tags)
        return FeedResult(
            source_id=source_id,
            status="ok",
            articles=tuple(articles),
            etag=response.headers.get("etag"),
            last_modified=response.headers.get("last-modified"),
            fetched_at=datetime.now(UTC),
        )

    return FeedResult(source_id=source_id, status="timeout", error="retries exhausted")
