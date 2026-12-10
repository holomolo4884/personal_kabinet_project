"""Расписание и серии привычек. Чистые функции, даты передаются явно.

Правила (см. ADR-0006):
- маска расписания: bit 0 = Пн … bit 6 = Вс, совпадает с date.weekday();
- серия идёт только по запланированным дням, незапланированные её не рвут;
- опорный день, если он запланирован и не отмечен, серию не обнуляет;
- окно расчёта ограничено STREAK_WINDOW_DAYS.
"""

from dataclasses import dataclass
from datetime import date, timedelta

from app.domain.errors import HabitError

WEEKDAY_LABELS = ("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс")
ALL_DAYS_MASK = 127
WEEKDAYS_MASK = 31  # Пн..Пт
WEEKEND_MASK = 96  # Сб, Вс
STREAK_WINDOW_DAYS = 366
RATE_WINDOW_DAYS = 30
RECENT_DAYS = 14
TITLE_MAX = 80
EMOJI_MAX = 8
COLORS = ("emerald", "sky", "violet", "amber", "rose", "teal")


@dataclass(frozen=True, slots=True)
class DayCell:
    day: date
    scheduled: bool
    done: bool
    future: bool


def mask_from_weekdays(weekdays: list[int]) -> int:
    mask = 0
    for wd in weekdays:
        mask |= 1 << wd
    return mask


def weekdays_from_mask(mask: int) -> list[int]:
    return [wd for wd in range(7) if mask & (1 << wd)]


def is_scheduled(mask: int, day: date) -> bool:
    return bool(mask & (1 << day.weekday()))


def schedule_label(mask: int) -> str:
    if mask == ALL_DAYS_MASK:
        return "Ежедневно"
    if mask == WEEKDAYS_MASK:
        return "По будням"
    if mask == WEEKEND_MASK:
        return "По выходным"
    return ", ".join(WEEKDAY_LABELS[wd] for wd in weekdays_from_mask(mask))


def current_streak(mask: int, done: set[date], anchor: date) -> int:
    streak = 0
    day = anchor
    limit = anchor - timedelta(days=STREAK_WINDOW_DAYS)
    first = True
    while day > limit:
        if is_scheduled(mask, day):
            if day in done:
                streak += 1
            elif not first:
                break
        first = False
        day -= timedelta(days=1)
    return streak


def longest_streak(mask: int, done: set[date], start: date, end: date) -> int:
    best = run = 0
    day = start
    while day <= end:
        if is_scheduled(mask, day):
            if day in done:
                run += 1
                best = max(best, run)
            else:
                run = 0
        day += timedelta(days=1)
    return best


def completion(mask: int, done: set[date], anchor: date, today: date) -> tuple[int, int]:
    """(выполнено, запланировано) за RATE_WINDOW_DAYS дней. Будущее не считаем."""
    end = min(anchor, today)
    day = end - timedelta(days=RATE_WINDOW_DAYS - 1)
    scheduled = completed = 0
    while day <= end:
        if is_scheduled(mask, day):
            scheduled += 1
            if day in done:
                completed += 1
        day += timedelta(days=1)
    return completed, scheduled


def recent_cells(
    mask: int, done: set[date], anchor: date, today: date, count: int = RECENT_DAYS
) -> list[DayCell]:
    start = anchor - timedelta(days=count - 1)
    return [
        DayCell(
            day=start + timedelta(days=i),
            scheduled=is_scheduled(mask, start + timedelta(days=i)),
            done=start + timedelta(days=i) in done,
            future=start + timedelta(days=i) > today,
        )
        for i in range(count)
    ]


def validate_title(raw: str) -> str:
    title = raw.strip()
    if not title:
        raise HabitError(
            "Название привычки не может быть пустым",
            code="habit_title_required",
            field="title",
        )
    if len(title) > TITLE_MAX:
        raise HabitError(
            f"Название не длиннее {TITLE_MAX} символов",
            code="habit_title_long",
            field="title",
        )
    return title


def validate_emoji(raw: str) -> str:
    emoji = raw.strip() or "✅"
    if len(emoji) > EMOJI_MAX:
        raise HabitError("Слишком длинный значок", code="habit_emoji_long", field="emoji")
    return emoji


def validate_color(raw: str) -> str:
    if raw not in COLORS:
        raise HabitError("Неизвестный цвет", code="habit_color_invalid", field="color")
    return raw


def validate_weekdays(days: list[int]) -> int:
    if not days:
        raise HabitError(
            "Выберите хотя бы один день недели",
            code="habit_weekdays_empty",
            field="weekdays",
        )
    for wd in days:
        if not 0 <= wd <= 6:
            raise HabitError(
                "День недели от 0 (Пн) до 6 (Вс)",
                code="habit_weekdays_range",
                field="weekdays",
            )
    return mask_from_weekdays(sorted(set(days)))
