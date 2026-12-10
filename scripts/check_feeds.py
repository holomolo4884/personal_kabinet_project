"""Скачивает текущие RSS-ленты и сохраняет в fixtures/<source_id>.json.

Запуск: make check-feeds
Коммитит артефакты в репозиторий — это демо-данные, не кэш пользователя.
"""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path

import httpx
import yaml

from app.clients.rss import fetch_feed
from app.domain.news import clean_html, truncate

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "feeds.yaml"
OUT = ROOT / "fixtures"
SUMMARY_MAX = 400


async def main() -> None:
    OUT.mkdir(exist_ok=True)
    raw = yaml.safe_load(DATA.read_text(encoding="utf-8"))
    sources = raw.get("sources", []) if isinstance(raw, dict) else []

    async with httpx.AsyncClient() as client:
        for source in sources:
            sid = source["id"]
            print(f"→ {sid}: {source['url']}")
            result = await fetch_feed(
                client,
                sid,
                source["url"],
                source.get("lang", "ru"),
                source.get("tags", []),
            )
            if result.status != "ok":
                print(f"  ✗ {result.status}: {result.error}")
                continue

            # Ограничиваем снапшот 30 статьями — остальное не нужно для демо.
            payload = {
                "source_id": sid,
                "fetched_at": datetime.now(UTC).isoformat(),
                "articles": [
                    {
                        "url": a.url,
                        "title": a.title,
                        "summary": truncate(clean_html(a.summary), SUMMARY_MAX),
                        "published_at": a.published_at.isoformat(),
                        "lang": a.lang,
                        "tags": a.tags,
                    }
                    for a in result.articles[:30]
                ],
            }
            (OUT / f"{sid}.json").write_text(
                json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            print(f"  ✓ {len(payload['articles'])} статей")


if __name__ == "__main__":
    asyncio.run(main())
