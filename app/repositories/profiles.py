"""Репозиторий агрегата «профиль»: сессия, профиль, интересы, параметры адаптации.

Порядок записи задаём явно: сначала родительская строка sessions, затем дочерние.
На неявный порядок unit of work без relationship() не полагаемся.
"""

from datetime import date

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.adaptation import AdaptParams
from app.domain.tiles import default_tiles
from app.models import (
    AdaptEvent,
    AdaptParamsRow,
    Feedback,
    Interest,
    Profile,
    VisitorSession,
    WeightDelta,
)

DEFAULT_INTERESTS = ("tech", "science", "space")


async def get_session(db: AsyncSession, sid: str) -> VisitorSession | None:
    return await db.get(VisitorSession, sid)


async def create_session(db: AsyncSession, sid: str, today: date, tz: str) -> VisitorSession:
    session = VisitorSession(id=sid)
    db.add(session)
    await db.flush()  # родитель обязан существовать до вставки дочерних строк

    db.add(
        Profile(
            session_id=sid,
            timezone=tz,
            selected_date=today,
            tile_layout=default_tiles(),
        )
    )
    db.add(AdaptParamsRow(session_id=sid, **AdaptParams().as_dict()))
    for tag in DEFAULT_INTERESTS:
        db.add(Interest(session_id=sid, tag=tag, priority=1.0))

    await db.flush()
    return session


async def get_profile(db: AsyncSession, sid: str) -> Profile:
    profile = await db.get(Profile, sid)
    if profile is None:  # сессия есть, профиля нет — битое состояние, чиним на месте
        profile = Profile(
            session_id=sid,
            selected_date=date.today(),
            tile_layout=default_tiles(),
        )
        db.add(profile)
        await db.flush()
    return profile


async def list_interests(db: AsyncSession, sid: str) -> list[Interest]:
    stmt = select(Interest).where(Interest.session_id == sid).order_by(Interest.id)
    rows = await db.scalars(stmt)
    return list(rows)


async def replace_interests(db: AsyncSession, sid: str, tags: list[str]) -> list[Interest]:
    """Меняем ТОЛЬКО приор. weight_deltas не трогаем — обучение переживает смену интересов."""
    await db.execute(delete(Interest).where(Interest.session_id == sid))
    for tag in tags:
        db.add(Interest(session_id=sid, tag=tag, priority=1.0))
    await db.flush()
    return await list_interests(db, sid)


async def get_params(db: AsyncSession, sid: str) -> AdaptParamsRow:
    row = await db.get(AdaptParamsRow, sid)
    if row is None:
        row = AdaptParamsRow(session_id=sid, **AdaptParams().as_dict())
        db.add(row)
        await db.flush()
    return row


async def list_deltas(db: AsyncSession, sid: str) -> list[WeightDelta]:
    rows = await db.scalars(select(WeightDelta).where(WeightDelta.session_id == sid))
    return list(rows)


async def reset_state(db: AsyncSession, sid: str, scope: str) -> None:
    """deltas — только веса; learning — веса + журнал + оценки; all — всё состояние сессии."""
    if scope in {"deltas", "learning"}:
        await db.execute(delete(WeightDelta).where(WeightDelta.session_id == sid))
    if scope == "learning":
        await db.execute(delete(AdaptEvent).where(AdaptEvent.session_id == sid))
        await db.execute(delete(Feedback).where(Feedback.session_id == sid))
    if scope == "all":
        # Один DELETE по родителю: дочерние строки уберёт ON DELETE CASCADE.
        # Работает потому, что PRAGMA foreign_keys=ON выставляется на каждом коннекте.
        await db.execute(delete(VisitorSession).where(VisitorSession.id == sid))
    await db.flush()
