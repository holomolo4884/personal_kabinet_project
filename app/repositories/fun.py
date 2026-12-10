"""Доступ к результатам развлечений (таблица draws).

Правило хранилища (ADR-0010): одна запись на (session, day, kind) —
новое явное действие заменяет предыдущий результат того же дня.
"""

from datetime import date

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Draw


async def get_draws(db: AsyncSession, sid: str, day: date) -> list[Draw]:
    stmt = select(Draw).where(Draw.session_id == sid, Draw.day == day)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def save_draw(
    db: AsyncSession, sid: str, day: date, kind: str, payload: dict, seed: str
) -> Draw:
    await db.execute(delete(Draw).where(Draw.session_id == sid, Draw.day == day, Draw.kind == kind))
    row = Draw(session_id=sid, day=day, kind=kind, payload=payload, seed=seed)
    db.add(row)
    await db.flush()
    return row
