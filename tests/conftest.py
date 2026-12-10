from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from asgi_lifespan import LifespanManager
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.db import Database
from app.main import create_app
from app.models import Article, Source


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        database_url=f"sqlite+aiosqlite:///{tmp_path}/test.db",
        news_mode="snapshot",
        cookie_secure=False,
        seed_demo=False,
        _env_file=None,
    )


@pytest.fixture
async def app(settings: Settings) -> AsyncIterator[FastAPI]:
    application = create_app(settings)
    # Отдаём сам FastAPI-инстанс, а не LifespanManager.app:
    # тот — функция-обёртка для проброса lifespan-state, у неё нет .state.
    async with LifespanManager(application):
        yield application


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac


@pytest.fixture
async def other_client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    """Второй браузер на том же приложении — проверка изоляции посетителей."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac


@pytest.fixture
async def db_session(app: FastAPI) -> AsyncIterator[AsyncSession]:
    """Даёт асинхронную сессию БД для тестов, требующих прямого доступа."""
    db: Database = app.state.db
    async for session in db.session():
        yield session


@pytest.fixture
async def seed_sources(db_session: AsyncSession) -> None:
    """Заполняет таблицу sources тестовыми данными."""
    sources = [
        Source(
            id="test_feed",
            name="Test Feed",
            url="http://example.com/rss",
            enabled=True,
            tags=["test"],
        ),
        Source(
            id="another_feed",
            name="Another Feed",
            url="http://example.com/another",
            enabled=True,
            tags=["news"],
        ),
    ]
    for source in sources:
        db_session.add(source)
    await db_session.commit()


@pytest.fixture
async def cache_articles(db_session: AsyncSession, seed_sources: None) -> None:
    """Заполняет таблицу articles тестовыми данными."""
    now = datetime.now(UTC)
    articles = [
        Article(
            url_hash=f"hash{i}",
            url=f"http://example.com/article{i}",
            title=f"Test Article {i}",
            summary=f"Summary for article {i}",
            source_id="test_feed",
            published_at=now - timedelta(hours=i),
            tags=["test", "python"] if i % 2 == 0 else ["news"],
            matched={},
            fetched_at=now,
        )
        for i in range(5)
    ]
    for article in articles:
        db_session.add(article)
    await db_session.commit()
