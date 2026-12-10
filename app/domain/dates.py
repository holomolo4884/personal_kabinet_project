"""Возраст, валидация даты рождения, ближайший день рождения.

Политика 29 февраля: в невисокосный год день рождения наступает 1 марта.
Это естественным образом даёт сравнение кортежей (month, day).
"""

from datetime import date, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.domain.errors import BirthDateError, DayError, TimezoneError

MIN_BIRTH_DATE = date(1900, 1, 1)
MAX_AGE_YEARS = 120


def today_in(tz_name: str) -> date:
    return datetime.now(zone(tz_name)).date()


def zone(tz_name: str) -> ZoneInfo:
    try:
        return ZoneInfo(tz_name)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise TimezoneError(f"Неизвестный часовой пояс: {tz_name}") from exc


def parse_birth_date(raw: str | None, today: date) -> date:
    if raw is None or not raw.strip():
        raise BirthDateError("Укажите дату рождения", code="birth_date_required")
    try:
        parsed = date.fromisoformat(raw.strip())
    except ValueError as exc:
        raise BirthDateError(
            "Дата должна быть в формате ГГГГ-ММ-ДД", code="birth_date_format"
        ) from exc

    if parsed > today:
        raise BirthDateError("Дата рождения не может быть в будущем", code="birth_date_future")
    if parsed < MIN_BIRTH_DATE:
        raise BirthDateError(
            f"Дата раньше {MIN_BIRTH_DATE.isoformat()} — проверьте год", code="birth_date_too_early"
        )
    if calculate_age(parsed, today) > MAX_AGE_YEARS:
        raise BirthDateError(
            f"Возраст больше {MAX_AGE_YEARS} лет — проверьте дату", code="birth_date_too_old"
        )
    return parsed


def calculate_age(birth: date, today: date) -> int:
    if today < birth:
        raise BirthDateError("Дата рождения в будущем", code="birth_date_future")
    had_birthday = (today.month, today.day) >= (birth.month, birth.day)
    return today.year - birth.year - (0 if had_birthday else 1)


def next_birthday(birth: date, today: date) -> date:
    """29.02 в невисокосный год переносится на 01.03 — та же политика, что и в возрасте."""
    for year in (today.year, today.year + 1):
        try:
            candidate = birth.replace(year=year)
        except ValueError:
            candidate = date(year, 3, 1)
        if candidate >= today:
            return candidate
    raise AssertionError("unreachable")


def days_until_birthday(birth: date, today: date) -> int:
    return (next_birthday(birth, today) - today).days


def parse_day(raw: str | None, default: date) -> date:
    """Разбор даты из query-параметра. Пустое значение = день по умолчанию."""
    if raw is None or not raw.strip():
        return default
    try:
        return date.fromisoformat(raw.strip())
    except ValueError as exc:
        raise DayError("Дата должна быть в формате ГГГГ-ММ-ДД", code="day_format") from exc
