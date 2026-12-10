"""Оркестрация развлечений: день и явные действия (Таро, кубик).

Правила повторов (ADR-0010):
- «карта дня» детерминирована по знаку и дате: повторный вызов не меняет результат;
- свободная карта и бросок кубика — случайные, сохраняются на день
  и заменяются только новым явным действием (повторный вызов = новое значение);
- для будущего дня результат получить нельзя (гороскоп/установку — можно посмотреть).
"""

from __future__ import annotations

from dataclasses import asdict
from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain import entertainment as fun_domain
from app.domain.errors import DayError, FunError
from app.domain.zodiac import sign_for, ZodiacSign
from app.models import Profile
from app.repositories import fun as fun_repo
from app.repositories import profiles as repo
from app.schemas.api import FunDayOut, HoroscopeOut, TarotCardOut, ZodiacOut


def _sign_key(profile: Profile) -> str:
    """Гость без даты рождения — «guest»: гороскопа нет, карта дня — общая."""
    if profile.birth_date is None:
        return "guest"
    return sign_for(profile.birth_date).key


def _zodiac_out(sign: ZodiacSign) -> ZodiacOut:
    return ZodiacOut(**asdict(sign))


def _tarot_out(index: int) -> TarotCardOut:
    card = fun_domain.card_by_index(index)
    return TarotCardOut(
        index=card.index,
        key=card.key,
        name_ru=card.name_ru,
        emoji=card.emoji,
        meaning=card.meaning,
    )


async def build_day(db: AsyncSession, sid: str, day: date, today: date) -> FunDayOut:
    """Всё развлекательное для выбранного дня: детерминированное + сохранённые результаты."""
    profile = await repo.get_profile(db, sid)
    sign_key = _sign_key(profile)

    horoscope_text = None
    zodiac = None
    if profile.birth_date is not None:
        zodiac = _zodiac_out(sign_for(profile.birth_date))
        horoscope_text = fun_domain.horoscope_for(sign_key, day)

    draws = {d.kind: d.payload for d in await fun_repo.get_draws(db, sid, day)}
    tarot_day = draws.get("tarot_day")
    tarot_free = draws.get("tarot_free")
    dice = draws.get("dice")

    return FunDayOut(
        day=day,
        is_future=day > today,
        horoscope=HoroscopeOut(sign=zodiac, text=horoscope_text or ""),
        setup=fun_domain.setup_for(day),
        tarot_day=_tarot_out(tarot_day["index"]) if tarot_day else None,
        tarot_free=_tarot_out(tarot_free["index"]) if tarot_free else None,
        dice_face=dice.get("face") if dice else None,
        disclaimer=fun_domain.DISCLAIMER,
    )


async def draw(db: AsyncSession, sid: str, kind: str, day: date, today: date) -> FunDayOut:
    """Явное действие пользователя: вытаскивает карту или бросает кубик и сохраняет на день."""
    if day > today:
        raise DayError(
            "Нельзя получить результат для будущего дня", code="fun_day_future", field="date"
        )

    profile = await repo.get_profile(db, sid)
    sign_key = _sign_key(profile)

    if kind == "tarot_day":
        card = fun_domain.daily_tarot_card(sign_key, day)
        await fun_repo.save_draw(db, sid, day, "tarot_day", {"index": card.index}, "deterministic")
    elif kind == "tarot_free":
        card, seed = fun_domain.random_tarot_card()
        await fun_repo.save_draw(db, sid, day, "tarot_free", {"index": card.index}, seed)
    elif kind == "dice":
        face, seed = fun_domain.random_dice_roll()
        await fun_repo.save_draw(db, sid, day, "dice", {"face": face}, seed)
    else:
        raise FunError(f"Неизвестное действие: {kind}", code="fun_kind_unknown")

    await db.commit()
    return await build_day(db, sid, day, today)
