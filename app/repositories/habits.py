"""Доступ к привычкам и отметкам. Владение проверяется через session_id.

Порядок записи явный (ADR-0005): родитель существует до дочерних строк.
Удаление привычки отдаём БД — habit_logs уберёт ON DELETE CASCADE.
"""

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Habit, HabitLog


async def list_active(db: AsyncSession, sid: str) -> list[Habit]:
    stmt = (
        select(Habit)
        .where(Habit.session_id == sid, Habit.archived_at.is_(None))
        .order_by(Habit.sort_order, Habit.id)
    )
    return list(await db.scalars(stmt))


async def get_owned(db: AsyncSession, sid: str, habit_id: int) -> Habit | None:
    stmt = select(Habit).where(Habit.id == habit_id, Habit.session_id == sid)
    return await db.scalar(stmt)


async def next_sort_order(db: AsyncSession, sid: str) -> int:
    stmt = select(func.coalesce(func.max(Habit.sort_order), -1)).where(Habit.session_id == sid)
    value = await db.scalar(stmt)
    return int(value if value is not None else -1) + 1


async def create(
    db: AsyncSession, sid: str, title: str, emoji: str, color: str, mask: int, sort_order: int
) -> Habit:
    habit = Habit(
        session_id=sid,
        title=title,
        emoji=emoji,
        color=color,
        schedule_mask=mask,
        sort_order=sort_order,
    )
    db.add(habit)
    await db.flush()
    return habit


async def logs_in_range(
    db: AsyncSession, habit_ids: list[int], start: date, end: date
) -> list[HabitLog]:
    if not habit_ids:
        return []
    stmt = select(HabitLog).where(
        HabitLog.habit_id.in_(habit_ids),
        HabitLog.day >= start,
        HabitLog.day <= end,
        HabitLog.done.is_(True),
    )
    return list(await db.scalars(stmt))


async def set_log(db: AsyncSession, habit_id: int, day: date, done: bool) -> None:
    stmt = select(HabitLog).where(HabitLog.habit_id == habit_id, HabitLog.day == day)
    row = await db.scalar(stmt)
    if row is None:
        db.add(HabitLog(habit_id=habit_id, day=day, done=done))
    else:
        row.done = done
    await db.flush()


async def reorder(db: AsyncSession, sid: str, ids: list[int]) -> None:
    habits = {h.id: h for h in await list_active(db, sid)}
    for index, habit_id in enumerate(ids):
        habit = habits.get(habit_id)
        if habit is not None:
            habit.sort_order = index
    await db.flush()
