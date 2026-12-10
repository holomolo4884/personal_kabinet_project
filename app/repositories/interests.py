from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Interest, WeightDelta


async def get_interests(db: AsyncSession, session_id: str) -> list[Interest]:
    stmt = select(Interest).where(Interest.session_id == session_id)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def set_interests(db: AsyncSession, session_id: str, tags: list[str]) -> None:
    # Удаляем старые интересы
    await db.execute(delete(Interest).where(Interest.session_id == session_id))
    # Добавляем новые
    for tag in tags:
        db.add(Interest(session_id=session_id, tag=tag, priority=1.0))
    await db.commit()


async def update_weight(db: AsyncSession, session_id: str, tag: str, delta: float) -> None:
    """Обновляет вес интереса через таблицу weight_deltas."""
    stmt = select(WeightDelta).where(
        WeightDelta.session_id == session_id,
        WeightDelta.key_type == "tag",
        WeightDelta.key == tag,
    )
    result = await db.execute(stmt)
    row = result.scalar_one_or_none()

    if row is None:
        # Создаём новую запись
        db.add(
            WeightDelta(
                session_id=session_id,
                key_type="tag",
                key=tag,
                delta=delta,
            )
        )
    else:
        # Обновляем существующую
        row.delta += delta

    await db.commit()
