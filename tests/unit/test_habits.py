from datetime import date, timedelta

import pytest

from app.domain.errors import HabitError
from app.domain.habits import (
    ALL_DAYS_MASK,
    WEEKDAYS_MASK,
    WEEKEND_MASK,
    completion,
    current_streak,
    is_scheduled,
    longest_streak,
    mask_from_weekdays,
    recent_cells,
    schedule_label,
    validate_color,
    validate_title,
    validate_weekdays,
    weekdays_from_mask,
)

THU = date(2026, 12, 10)  # четверг
WED = date(2026, 12, 9)
TUE = date(2026, 12, 8)
MON = date(2026, 12, 7)
SUN = date(2026, 12, 6)
SAT = date(2026, 12, 5)
FRI = date(2026, 12, 4)


def test_mask_roundtrip() -> None:
    assert mask_from_weekdays([0, 2, 4]) == 0b0010101
    assert weekdays_from_mask(0b0010101) == [0, 2, 4]
    assert mask_from_weekdays(list(range(7))) == ALL_DAYS_MASK


@pytest.mark.parametrize(
    ("mask", "label"),
    [(ALL_DAYS_MASK, "Ежедневно"), (WEEKDAYS_MASK, "По будням"), (WEEKEND_MASK, "По выходным")],
)
def test_schedule_labels(mask: int, label: str) -> None:
    assert schedule_label(mask) == label


def test_custom_schedule_label() -> None:
    assert schedule_label(mask_from_weekdays([0, 2, 4])) == "Пн, Ср, Пт"


def test_is_scheduled() -> None:
    assert is_scheduled(WEEKDAYS_MASK, THU)
    assert not is_scheduled(WEEKDAYS_MASK, SAT)
    assert is_scheduled(WEEKEND_MASK, SUN)


def test_daily_streak() -> None:
    assert current_streak(ALL_DAYS_MASK, {THU, WED, TUE}, THU) == 3


def test_unmarked_anchor_does_not_break_streak() -> None:
    """День ещё не закончился — серия считается с предыдущего дня."""
    assert current_streak(ALL_DAYS_MASK, {WED, TUE}, THU) == 2


def test_gap_breaks_streak() -> None:
    assert current_streak(ALL_DAYS_MASK, {TUE, MON}, THU) == 0


def test_unscheduled_days_do_not_break_streak() -> None:
    done = {FRI, MON, TUE, WED, THU}
    assert current_streak(WEEKDAYS_MASK, done, THU) == 5


def test_weekend_streak_from_weekday_anchor() -> None:
    assert current_streak(WEEKEND_MASK, {SAT, SUN}, THU) == 2


def test_longest_streak() -> None:
    done = {date(2026, 12, d) for d in (1, 2, 3, 4, 5)} | {MON, TUE, WED, THU}
    assert longest_streak(ALL_DAYS_MASK, done, date(2026, 11, 25), THU) == 5


def test_completion_counts_only_scheduled() -> None:
    done = {THU, WED, TUE}
    completed, scheduled = completion(WEEKDAYS_MASK, done, THU, THU)
    assert completed == 3
    assert scheduled == 22  # будни за 30 дней, окно 11.11–10.12


def test_completion_ignores_future() -> None:
    future = THU + timedelta(days=10)
    completed, scheduled = completion(ALL_DAYS_MASK, set(), future, THU)
    assert completed == 0
    assert scheduled == 30


def test_recent_cells_length_and_flags() -> None:
    cells = recent_cells(ALL_DAYS_MASK, {THU}, THU, THU)
    assert len(cells) == 14
    assert cells[-1].done is True
    assert cells[-1].future is False


@pytest.mark.parametrize(
    ("raw", "code"),
    [("", "habit_title_required"), ("   ", "habit_title_required"), ("x" * 81, "habit_title_long")],
)
def test_title_errors(raw: str, code: str) -> None:
    with pytest.raises(HabitError) as exc:
        validate_title(raw)
    assert exc.value.code == code


def test_weekdays_errors() -> None:
    with pytest.raises(HabitError) as empty:
        validate_weekdays([])
    assert empty.value.code == "habit_weekdays_empty"
    with pytest.raises(HabitError) as rng:
        validate_weekdays([7])
    assert rng.value.code == "habit_weekdays_range"


def test_color_error() -> None:
    with pytest.raises(HabitError):
        validate_color("crimson")


def test_weekdays_deduped() -> None:
    assert validate_weekdays([1, 1, 0]) == 0b0000011
