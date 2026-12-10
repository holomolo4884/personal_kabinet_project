"""Сидирование источников и загрузка фикстур.

Источники — из data/feeds.yaml. Фикстуры — реальные снапшоты RSS из fixtures/,
полученные скриптом `make check-feeds`. При недоступности источника в live-режиме
сервис деградирует в фикстуры автоматически (см. services/news.py).
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import yaml
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.news import ParsedArticle, url_hash
from app.repositories import news as news_repo

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"


async def seed_sources(db: AsyncSession) -> int:
    """Заполняет sources из data/feeds.yaml, если таблица пустая."""
    existing = await news_repo.list_sources(db)
    if existing:
        return 0

    path = DATA_DIR / "feeds.yaml"
    if not path.is_file():
        return 0

    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    items = raw.get("sources", []) if isinstance(raw, dict) else []
    for item in items:
        await news_repo.upsert_source(
            db,
            {
                "id": item["id"],
                "name": item["name"],
                "url": item["url"],
                "lang": item.get("lang", "ru"),
                "tags": item.get("tags", []),
                "enabled": item.get("enabled", True),
                "political": item.get("political", False),
                "last_status": "unknown",
            },
        )
    await db.commit()
    return len(items)


def load_fixtures(source_ids: set[str] | None = None) -> list[ParsedArticle]:
    """Читает все fixtures/*.json и возвращает плоский список статей.

    Каждый JSON: {"source_id": "...", "fetched_at": "...", "articles": [...]}.
    Файлы создаются скриптом `make check-feeds` и коммитятся в репозиторий.
    """
    if not FIXTURES_DIR.is_dir():
        return []
    result: list[ParsedArticle] = []
    for path in sorted(FIXTURES_DIR.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        source_id = data.get("source_id")
        if source_ids is not None and source_id not in source_ids:
            continue
        fetched_at = datetime.fromisoformat(data.get("fetched_at", datetime.now(UTC).isoformat()))
        for item in data.get("articles", []):
            link = item.get("url")
            if not link:
                continue
            result.append(
                ParsedArticle(
                    url=link,
                    url_hash=url_hash(link),
                    title=item.get("title", ""),
                    summary=item.get("summary", ""),
                    published_at=datetime.fromisoformat(
                        item.get("published_at", fetched_at.isoformat())
                    ),
                    source_id=source_id or path.stem,
                    lang=item.get("lang", "ru"),
                    tags=item.get("tags", []),
                )
            )
    return result
