from datetime import date

import pytest

from app.domain.dates import (
    calculate_age,
    days_until_birthday,
    next_birthday,
    parse_birth_date,
)
from app.domain.errors import BirthDateError
from app.domain.zodiac import sign_for

TODAY = date(2026, 12, 10)


@pytest.mark.parametrize(
    ("birth", "expected"),
    [
        (date(1990, 12, 10), 36),  # день рождения сегодня
        (date(1990, 12, 11), 35),  # завтра
        (date(1990, 12, 9), 36),
        (date(2000, 1, 1), 26),
        (date(1900, 1, 1), 126),
    ],
)
def test_age(birth: date, expected: int) -> None:
    assert calculate_age(birth, TODAY) == expected


def test_leap_birthday_policy_non_leap_year() -> None:
    """29.02 в невисокосный год: 28.02 ещё не ДР, 01.03 — уже ДР."""
    birth = date(2000, 2, 29)
    assert calculate_age(birth, date(2026, 2, 28)) == 25
    assert calculate_age(birth, date(2026, 3, 1)) == 26
    assert next_birthday(birth, date(2026, 2, 28)) == date(2026, 3, 1)


def test_leap_birthday_in_leap_year() -> None:
    birth = date(2000, 2, 29)
    assert calculate_age(birth, date(2028, 2, 29)) == 28
    assert next_birthday(birth, date(2028, 2, 28)) == date(2028, 2, 29)


def test_days_until_birthday_wraps_year() -> None:
    assert days_until_birthday(date(1990, 1, 5), TODAY) == 26


@pytest.mark.parametrize(
    ("raw", "code"),
    [
        (None, "birth_date_required"),
        ("   ", "birth_date_required"),
        ("10.12.1990", "birth_date_format"),
        ("1990-13-01", "birth_date_format"),
        ("2027-01-01", "birth_date_future"),
        ("1899-12-31", "birth_date_too_early"),
        ("1900-01-01", "birth_date_too_old"),
    ],
)
def test_validation_errors(raw: str | None, code: str) -> None:
    with pytest.raises(BirthDateError) as exc:
        parse_birth_date(raw, TODAY)
    assert exc.value.code == code


def test_validation_accepts_valid() -> None:
    assert parse_birth_date(" 1990-05-15 ", TODAY) == date(1990, 5, 15)


@pytest.mark.parametrize(
    ("month", "day", "key"),
    [
        (1, 19, "capricorn"),
        (1, 20, "aquarius"),
        (2, 18, "aquarius"),
        (2, 19, "pisces"),
        (3, 20, "pisces"),
        (3, 21, "aries"),
        (4, 19, "aries"),
        (4, 20, "taurus"),
        (5, 20, "taurus"),
        (5, 21, "gemini"),
        (6, 20, "gemini"),
        (6, 21, "cancer"),
        (7, 22, "cancer"),
        (7, 23, "leo"),
        (8, 22, "leo"),
        (8, 23, "virgo"),
        (9, 22, "virgo"),
        (9, 23, "libra"),
        (10, 22, "libra"),
        (10, 23, "scorpio"),
        (11, 21, "scorpio"),
        (11, 22, "sagittarius"),
        (12, 21, "sagittarius"),
        (12, 22, "capricorn"),
        (1, 1, "capricorn"),
        (12, 31, "capricorn"),
        (2, 29, "pisces"),
    ],
)
def test_zodiac_boundaries(month: int, day: int, key: str) -> None:
    assert sign_for(date(2000, month, day)).key == key
