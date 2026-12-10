"""Домен новостей: парсинг RSS, нормализация URL, очистка текста.

Чистые функции. I/O живёт в clients/rss.py и services/news.py.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from html import unescape
from urllib.parse import urlparse

from app.domain.errors import DomainError

URL_HASH_ALGO = "sha256"
URL_HASH_PREFIX = 16  # байт → 32 hex символа
SUMMARY_MAX = 400
TITLE_MAX = 300


class NewsError(DomainError):
    code = "news_error"


@dataclass(frozen=True, slots=True)
class ParsedArticle:
    url: str
    url_hash: str
    title: str
    summary: str
    published_at: datetime
    source_id: str
    lang: str
    tags: list[str]


def url_hash(url: str) -> str:
    """Стабильный идентификатор статьи. Нормализуем URL, чтобы дубли не плодились."""
    normalized = normalize_url(url)
    return hashlib.blake2b(normalized.encode(), digest_size=URL_HASH_PREFIX).hexdigest()


def normalize_url(raw: str) -> str:
    """Убираем трекеры и фрагменты — они не часть статьи."""
    parsed = urlparse(raw.strip())
    tracker_keys = {
        "utm_source",
        "utm_medium",
        "utm_campaign",
        "utm_term",
        "utm_content",
        "fbclid",
        "gclid",
        "yclid",
        "from",
    }
    if parsed.query:
        pairs = [
            p
            for p in parsed.query.split("&")
            if "=" in p and p.split("=", 1)[0].lower() not in tracker_keys
        ]
        query = "&".join(pairs)
    else:
        query = ""
    return parsed._replace(fragment="", query=query).geturl()


_STRIP_TAGS = re.compile(r"<[^>]+>")
_SPACES = re.compile(r"\s+")


def clean_html(raw: str) -> str:
    text = unescape(_STRIP_TAGS.sub(" ", raw or ""))
    return _SPACES.sub(" ", text).strip()


def truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    # Режем по последнему пробелу перед лимитом
    cut = text[:limit].rsplit(" ", 1)[0]
    return (cut or text[:limit]).rstrip() + "…"


def parse_feed_items(
    items: list, source_id: str, lang: str, tags: list[str]
) -> list[ParsedArticle]:
    """Превращаем сырые записи feedparser в доменные объекты.

    Невалидные статьи пропускаем: одна кривая запись не должна ломать всю ленту.
    """
    result: list[ParsedArticle] = []
    for item in items:
        try:
            article = _parse_one(item, source_id, lang, tags)
        except (ValueError, TypeError, KeyError):
            continue
        if article is not None:
            result.append(article)
    return result


def _parse_one(item: dict, source_id: str, lang: str, tags: list[str]) -> ParsedArticle | None:
    link = item.get("link")
    if not link:
        return None
    title = clean_html(item.get("title") or "")
    if not title:
        return None
    if len(title) > TITLE_MAX:
        title = truncate(title, TITLE_MAX - 1)

    summary = clean_html(item.get("summary") or item.get("description") or "")
    summary = truncate(summary, SUMMARY_MAX)

    published = _extract_date(item)

    return ParsedArticle(
        url=link,
        url_hash=url_hash(link),
        title=title,
        summary=summary,
        published_at=published,
        source_id=source_id,
        lang=lang,
        tags=list(tags),
    )


def _extract_date(item: dict) -> datetime:
    """feedparser отдаёт распарсенную дату в `published_parsed`/`updated_parsed`."""
    for key in ("published_parsed", "updated_parsed"):
        parsed = item.get(key)
        if parsed is not None:
            try:
                from time import mktime

                return datetime.fromtimestamp(mktime(parsed), tz=UTC)
            except (OverflowError, ValueError):
                continue
    return datetime.now(UTC)
