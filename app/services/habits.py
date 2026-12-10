"""Оркестрация привычек: сборка дня и истории, мутации с проверкой владения."""

from collections import defaultdict
from datetime import date, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.errors import DayError, HabitError, NotFoundError
from app.domain.habits import (
    STREAK_WINDOW_DAYS,
    DayCell,
    completion,
    current_streak,
    is_scheduled,
    longest_streak,
    recent_cells,
    schedule_label,
    validate_color,
    validate_emoji,
    validate_title,
    validate_weekdays,
    weekdays_from_mask,
)
from app.models import Habit
from app.repositories import habits as repo
from app.schemas.api import (
    DayCellOut,
    DayOut,
    DaySummaryOut,
    HabitCreate,
    HabitDayOut,
    HabitPatch,
    HabitStatsOut,
    HistoryCellOut,
    HistoryOut,
)

HISTORY_MAX_DAYS = 400
DEFAULT_HISTORY_DAYS = 120


def _cell_out(cell: DayCell) -> DayCellOut:
    return DayCellOut(day=cell.day, scheduled=cell.scheduled, done=cell.done, future=cell.future)


def _group(logs: list) -> dict[int, set[date]]:
    grouped: dict[int, set[date]] = defaultdict(set)
    for log in logs:
        grouped[log.habit_id].add(log.day)
    return grouped


def _habit_day(habit: Habit, day: date, today: date, done: set[date]) -> HabitDayOut:
    anchor = min(day, today)
    completed, scheduled = completion(habit.schedule_mask, done, day, today)
    return HabitDayOut(
        id=habit.id,
        title=habit.title,
        emoji=habit.emoji,
        color=habit.color,
        weekdays=weekdays_from_mask(habit.schedule_mask),
        schedule_label=schedule_label(habit.schedule_mask),
        scheduled=is_scheduled(habit.schedule_mask, day),
        done=day in done,
        streak=current_streak(habit.schedule_mask, done, anchor),
        best_streak=longest_streak(
            habit.schedule_mask, done, anchor - timedelta(days=STREAK_WINDOW_DAYS), anchor
        ),
        completed_30=completed,
        scheduled_30=scheduled,
        rate_30=round(completed / scheduled, 3) if scheduled else 0.0,
        recent=[_cell_out(c) for c in recent_cells(habit.schedule_mask, done, day, today)],
    )


async def build_day(db: AsyncSession, sid: str, day: date, today: date) -> DayOut:
    habits = await repo.list_active(db, sid)
    start = day - timedelta(days=STREAK_WINDOW_DAYS)
    grouped = _group(await repo.logs_in_range(db, [h.id for h in habits], start, day))

    items = [_habit_day(h, day, today, grouped.get(h.id, set())) for h in habits]
    scheduled = sum(1 for i in items if i.scheduled)
    done = sum(1 for i in items if i.done)
    return DayOut(
        selected_date=day,
        today=today,
        is_future=day > today,
        habits=items,
        summary=DaySummaryOut(
            scheduled=scheduled,
            done=done,
            rate=round(done / scheduled, 3) if scheduled else 0.0,
        ),
    )


async def build_history(
    db: AsyncSession, sid: str, date_from: date, date_to: date, today: date
) -> HistoryOut:
    if date_to < date_from:
        raise DayError("Начало периода позже конца", code="history_range")
    span = (date_to - date_from).days + 1
    if span > HISTORY_MAX_DAYS:
        raise DayError(f"Период не больше {HISTORY_MAX_DAYS} дней", code="history_range_long")

    habits = await repo.list_active(db, sid)
    grouped = _group(await repo.logs_in_range(db, [h.id for h in habits], date_from, date_to))

    cells: list[HistoryCellOut] = []
    for offset in range(span):
        day = date_from + timedelta(days=offset)
        cells.append(
            HistoryCellOut(
                day=day,
                scheduled=sum(1 for h in habits if is_scheduled(h.schedule_mask, day)),
                done=sum(1 for h in habits if day in grouped.get(h.id, set())),
                future=day > today,
            )
        )

    stats: list[HabitStatsOut] = []
    for habit in habits:
        done_days = grouped.get(habit.id, set())
        completed, scheduled = completion(habit.schedule_mask, done_days, date_to, today)
        stats.append(
            HabitStatsOut(
                id=habit.id,
                title=habit.title,
                emoji=habit.emoji,
                color=habit.color,
                completed=completed,
                scheduled=scheduled,
                rate=round(completed / scheduled, 3) if scheduled else 0.0,
                best_streak=longest_streak(
                    habit.schedule_mask, done_days, date_from, min(date_to, today)
                ),
            )
        )

    return HistoryOut(date_from=date_from, date_to=date_to, today=today, cells=cells, habits=stats)


async def _owned(db: AsyncSession, sid: str, habit_id: int) -> Habit:
    habit = await repo.get_owned(db, sid, habit_id)
    if habit is None:
        raise NotFoundError("Привычка не найдена")
    return habit


async def create_habit(db: AsyncSession, sid: str, payload: HabitCreate) -> int:
    habit = await repo.create(
        db,
        sid,
        validate_title(payload.title),
        validate_emoji(payload.emoji),
        validate_color(payload.color),
        validate_weekdays(payload.weekdays),
        await repo.next_sort_order(db, sid),
    )
    await db.commit()
    return habit.id


async def patch_habit(db: AsyncSession, sid: str, habit_id: int, payload: HabitPatch) -> None:
    habit = await _owned(db, sid, habit_id)
    if payload.title is not None:
        habit.title = validate_title(payload.title)
    if payload.emoji is not None:
        habit.emoji = validate_emoji(payload.emoji)
    if payload.color is not None:
        habit.color = validate_color(payload.color)
    if payload.weekdays is not None:
        habit.schedule_mask = validate_weekdays(payload.weekdays)
    await db.commit()


async def delete_habit(db: AsyncSession, sid: str, habit_id: int) -> None:
    habit = await _owned(db, sid, habit_id)
    await db.delete(habit)  # habit_logs уберёт ON DELETE CASCADE
    await db.commit()


async def reorder_habits(db: AsyncSession, sid: str, ids: list[int]) -> None:
    await repo.reorder(db, sid, ids)
    await db.commit()


async def set_log(
    db: AsyncSession, sid: str, habit_id: int, day: date, done: bool, today: date
) -> DayOut:
    await _owned(db, sid, habit_id)
    if day > today:
        raise HabitError(
            "Нельзя отметить привычку в будущем", code="habit_log_future", field="date"
        )
    await repo.set_log(db, habit_id, day, done)
    await db.commit()
    return await build_day(db, sid, day, today)
