"""Оркестрация новостей: fetch, ранжирование, объяснения, сигналы адаптации.

Три режима работы (LC_NEWS_MODE):
- live: идём в сеть, кэш в БД обновляется, при ошибке показываем кэш;
- cache: только БД, сеть не трогаем (CI, smoke-тесты);
- snapshot: только фикстуры из fixtures/*.json (деплой без сети).

Ранжирование детерминированное, объяснимое: каждая новость имеет список
вкладов фичей (интерес, свежесть, источник), который показывается в UI.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.rss import fetch_feed
from app.models import Article, Source
from app.repositories import news as news_repo
from app.repositories import profiles as profile_repo
from app.repositories.interests import update_weight
from app.seed import load_fixtures

LOG = logging.getLogger(__name__)


def _ensure_aware(dt: datetime) -> datetime:
    """SQLite возвращает naive datetime — приводим к UTC для корректных сравнений."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


async def fetch_and_cache(db: AsyncSession, mode: str = "live") -> dict[str, Any]:
    """Загружает RSS и обновляет кэш. Возвращает статистику."""
    sources = await news_repo.list_sources(db)
    enabled = [s for s in sources if s.enabled and not s.political]

    if mode == "snapshot":
        return await _load_snapshots(db, enabled)

    if mode == "cache":
        articles = await news_repo.list_articles(db, lang=None, limit=1000, since_days=None)
        return {
            "mode": "cache",
            "sources": len(enabled),
            "articles": len(articles),
            "article_list": articles,
        }

    # mode == "live"
    sources_ok = 0
    articles_new = 0
    errors = 0

    async with httpx.AsyncClient() as client:
        for source in enabled:
            result = await fetch_feed(
                client,
                source.id,
                source.url,
                source.lang,
                source.tags,
                etag=source.etag,
                last_modified=source.last_modified,
            )
            await news_repo.update_source_status(
                db,
                source.id,
                result.status,
                result.error,
                result.etag,
                result.last_modified,
                result.fetched_at,
            )
            if result.status == "ok":
                new_count = await news_repo.upsert_articles(db, result.articles)
                sources_ok += 1
                articles_new += new_count
            else:
                errors += 1
                LOG.warning("Source %s: %s (%s)", source.id, result.status, result.error)

    await db.commit()
    return {
        "mode": "live",
        "sources": sources_ok,
        "articles": articles_new,
        "errors": errors,
    }


async def _load_snapshots(db: AsyncSession, sources: list[Source]) -> dict[str, Any]:
    """Загружает фикстуры из fixtures/*.json и кэширует их в БД."""
    source_ids = {s.id for s in sources}
    articles = load_fixtures(source_ids)
    new_count = await news_repo.upsert_articles(db, articles)
    for source in sources:
        await news_repo.update_source_status(
            db,
            source.id,
            "ok",
            None,
            None,
            None,
            datetime.now(UTC),
        )
    await db.commit()
    return {"mode": "snapshot", "sources": len(sources), "articles": new_count}


async def list_news(
    db: AsyncSession,
    *,
    sid: str,
    interests: set[str],
    lang: str = "ru",
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Возвращает ранжированные новости с объяснениями."""
    articles = await news_repo.list_articles(db, lang=lang, limit=limit * 3, since_days=7)
    if not articles:
        return []

    # Читаем обученные веса
    deltas = {
        d.key: d.delta for d in await profile_repo.list_deltas(db, sid) if d.key_type == "tag"
    }

    # Простое ранжирование
    now = datetime.now(UTC)
    scored: list[tuple[float, Article, list[str]]] = []
    for article in articles:
        score, reasons = _score_article(article, interests, now, deltas)
        scored.append((score, article, reasons))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [
        {
            "id": article.id,
            "url": article.url,
            "title": article.title,
            "summary": article.summary,
            "source_id": article.source_id,
            "published_at": article.published_at.isoformat(),
            "tags": article.tags,
            "score": round(score, 3),
            "reasons": reasons,
        }
        for score, article, reasons in scored[:limit]
    ]


def _score_article(
    article: Article,
    interests: set[str],
    now: datetime,
    deltas: dict[str, float] | None = None,
) -> tuple[float, list[str]]:
    """Скоринг: Приоры + Обученные дельты + Свежесть."""
    score = 0.0
    reasons: list[str] = []
    deltas = deltas or {}

    article_tags = set(article.tags or [])

    # Релевантность интересам (база + обучение)
    for tag in article_tags:
        if tag in interests:
            delta = deltas.get(tag, 0.0)
            weight = 1.0 + delta
            score += weight * 2.0
            reasons.append(f"Интерес '{tag}' (вес: {weight:.2f})")

    # Свежесть
    published = _ensure_aware(article.published_at)
    age_hours = (now - published).total_seconds() / 3600
    freshness = 2.0 ** (-age_hours / 24.0)
    score += freshness * 3.0
    if freshness > 0.5:
        reasons.append("Свежая публикация")

    return score, reasons


async def process_signal(
    db: AsyncSession,
    user_id: str,
    article_id: int,
    signal_type: str,
) -> None:
    """Обрабатывает сигнал и обновляет веса интересов пользователя."""
    # Получаем статью
    article = await db.get(Article, article_id)
    if not article:
        raise ValueError("Article not found")

    # Определяем дельту
    delta = 0.15 if signal_type == "interesting" else -0.25

    # Обновляем веса для тегов статьи
    if article.tags:
        for tag in article.tags:
            await update_weight(db, user_id, tag, delta)

    await db.commit()


async def apply_signal(
    db: AsyncSession,
    session_id: str,
    article_id: int,
    signal_type: str,
) -> None:
    """Обрабатывает сигнал и обновляет веса интересов пользователя с записью в AdaptEvent."""
    from app.models import AdaptEvent
    from app.repositories.interests import update_weight

    article = await db.get(Article, article_id)
    if not article:
        raise ValueError("Article not found")

    delta = 0.15 if signal_type == "interesting" else -0.25
    changes = []

    if article.tags:
        for tag in article.tags:
            await update_weight(db, session_id, tag, delta)
            changes.append({"tag": tag, "delta": delta})

    # Записываем в журнал адаптации
    event = AdaptEvent(
        session_id=session_id,
        signal=signal_type,
        article_id=article.id,
        article_title=article.title,
        changes=changes,
        reason=f"Пользователь отметил статью как '{signal_type}'",
    )
    db.add(event)
    await db.commit()
