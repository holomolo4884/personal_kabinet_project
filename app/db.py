from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool

from app.models import Base

SCHEMA_VERSION = "1"


class Database:
    def __init__(self, url: str) -> None:
        self._url = url
        self._engine: AsyncEngine = self._build(url)
        self._maker = async_sessionmaker(self._engine, expire_on_commit=False)

    @staticmethod
    def _build(url: str) -> AsyncEngine:
        kwargs: dict = {"echo": False, "future": True}
        if url.startswith("sqlite"):
            if ":memory:" in url:
                kwargs |= {"poolclass": StaticPool, "connect_args": {"check_same_thread": False}}
            else:
                path = url.split("///")[-1]
                Path(path).parent.mkdir(parents=True, exist_ok=True)
                kwargs["connect_args"] = {"check_same_thread": False}
        engine = create_async_engine(url, **kwargs)

        if url.startswith("sqlite"):

            @event.listens_for(engine.sync_engine, "connect")
            def _pragmas(dbapi_conn: Any, _record: Any) -> None:
                cur = dbapi_conn.cursor()
                cur.execute("PRAGMA foreign_keys=ON")
                cur.execute("PRAGMA journal_mode=WAL")
                cur.close()

        return engine

    async def create_all(self) -> None:
        async with self._engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            await conn.execute(
                text("INSERT OR IGNORE INTO app_meta (key, value) VALUES ('schema_version', :v)"),
                {"v": SCHEMA_VERSION},
            )

    async def dispose(self) -> None:
        await self._engine.dispose()

    async def session(self) -> AsyncIterator[AsyncSession]:
        async with self._maker() as session:
            yield session
