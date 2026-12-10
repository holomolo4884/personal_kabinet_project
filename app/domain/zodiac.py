"""Западный тропический зодиак. Развлекательный элемент, астрономического смысла не несёт."""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, slots=True)
class ZodiacSign:
    key: str
    name_ru: str
    emoji: str
    period_ru: str


# (месяц, день начала, ключ). Порядок важен: ищем последнюю границу <= дате.
_BOUNDARIES: tuple[tuple[int, int, str], ...] = (
    (1, 20, "aquarius"),
    (2, 19, "pisces"),
    (3, 21, "aries"),
    (4, 20, "taurus"),
    (5, 21, "gemini"),
    (6, 21, "cancer"),
    (7, 23, "leo"),
    (8, 23, "virgo"),
    (9, 23, "libra"),
    (10, 23, "scorpio"),
    (11, 22, "sagittarius"),
    (12, 22, "capricorn"),
)

SIGNS: dict[str, ZodiacSign] = {
    "aries": ZodiacSign("aries", "Овен", "♈", "21.03 — 19.04"),
    "taurus": ZodiacSign("taurus", "Телец", "♉", "20.04 — 20.05"),
    "gemini": ZodiacSign("gemini", "Близнецы", "♊", "21.05 — 20.06"),
    "cancer": ZodiacSign("cancer", "Рак", "♋", "21.06 — 22.07"),
    "leo": ZodiacSign("leo", "Лев", "♌", "23.07 — 22.08"),
    "virgo": ZodiacSign("virgo", "Дева", "♍", "23.08 — 22.09"),
    "libra": ZodiacSign("libra", "Весы", "♎", "23.09 — 22.10"),
    "scorpio": ZodiacSign("scorpio", "Скорпион", "♏", "23.10 — 21.11"),
    "sagittarius": ZodiacSign("sagittarius", "Стрелец", "♐", "22.11 — 21.12"),
    "capricorn": ZodiacSign("capricorn", "Козерог", "♑", "22.12 — 19.01"),
    "aquarius": ZodiacSign("aquarius", "Водолей", "♒", "20.01 — 18.02"),
    "pisces": ZodiacSign("pisces", "Рыбы", "♓", "19.02 — 20.03"),
}


def sign_for(birth: date) -> ZodiacSign:
    """Границы включительны: 20.01 — уже Водолей, 19.01 — ещё Козерог."""
    key = "capricorn"  # 01.01 — 19.01 хвост Козерога прошлого года
    for month, day, candidate in _BOUNDARIES:
        if (month, day) <= (birth.month, birth.day):
            key = candidate
    return SIGNS[key]
