"""Доступ к articles и sources. Общий кэш для всех посетителей.

Порядок записи: сначала source, затем articles (ADR-0005). Но тут мы обновляем
source отдельно, а статьи — отдельным batch-INSERT, поэтому порядок уже явный.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Article, Source


async def list_sources(db: AsyncSession) -> list[Source]:
    return list(await db.scalars(select(Source).order_by(Source.id)))


async def upsert_source(db: AsyncSession, payload: dict) -> Source:
    """INSERT OR UPDATE по id. Не используем merge — он делает лишний SELECT."""
    row = await db.get(Source, payload["id"])
    if row is None:
        row = Source(**payload)
        db.add(row)
    else:
        for key, value in payload.items():
            if key != "id":
                setattr(row, key, value)
    await db.flush()
    return row


async def update_source_status(
    db: AsyncSession,
    source_id: str,
    status: str,
    error: str | None,
    etag: str | None,
    last_modified: str | None,
    fetched_at: datetime | None,
) -> None:
    row = await db.get(Source, source_id)
    if row is None:
        return
    row.last_status = status
    row.last_error = error
    row.last_fetch_at = fetched_at
    if etag is not None:
        row.etag = etag
    if last_modified is not None:
        row.last_modified = last_modified
    await db.flush()


async def upsert_articles(db: AsyncSession, articles: Sequence) -> int:
    """Batch INSERT … ON CONFLICT DO NOTHING. Возвращает число реально новых."""
    if not articles:
        return 0
    rows = [
        {
            "url_hash": a.url_hash,
            "url": a.url,
            "title": a.title,
            "summary": a.summary,
            "source_id": a.source_id,
            "published_at": a.published_at,
            "lang": a.lang,
            "tags": a.tags,
            "matched": {},
        }
        for a in articles
    ]
    stmt = sqlite_insert(Article).values(rows).on_conflict_do_nothing(index_elements=["url_hash"])
    result = await db.execute(stmt)
    await db.flush()
    return int(getattr(result, "rowcount", 0) or 0)


async def list_articles(
    db: AsyncSession,
    *,
    lang: str | None = None,
    tags: set[str] | None = None,
    limit: int = 50,
    since_days: int | None = 30,
) -> list[Article]:
    stmt = select(Article).order_by(Article.published_at.desc())
    if lang:
        stmt = stmt.where(Article.lang == lang)
    if since_days is not None:
        from datetime import UTC, datetime, timedelta

        cutoff = datetime.now(UTC) - timedelta(days=since_days)
        stmt = stmt.where(Article.published_at >= cutoff)
    if tags:
        # SQLite JSON: ищем пересечение массивов тегов статьи и запрошенных.
        # Для простоты и объяснимости: берём больше и фильтруем в Python.
        pass
    stmt = stmt.limit(limit * 3 if tags else limit)
    rows = list(await db.scalars(stmt))
    rows = [a for a in rows if set(a.tags or []) & tags][:limit] if tags else rows[:limit]
    return rows


async def purge_older_than(db: AsyncSession, days: int = 60) -> int:
    from datetime import UTC, datetime, timedelta

    cutoff = datetime.now(UTC) - timedelta(days=days)
    result = await db.execute(delete(Article).where(Article.published_at < cutoff))
    await db.flush()
    return int(getattr(result, "rowcount", 0) or 0)


async def count_articles(db: AsyncSession) -> int:
    result = await db.scalar(select(func.count()).select_from(Article))
    return int(result or 0)
