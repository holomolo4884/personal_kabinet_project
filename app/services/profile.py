from dataclasses import asdict
from datetime import date
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.domain.dates import (
    calculate_age,
    days_until_birthday,
    parse_birth_date,
    today_in,
    zone,
)
from app.domain.taxonomy import topics, validate_interests
from app.domain.zodiac import sign_for
from app.models import Profile
from app.repositories import profiles as repo
from app.schemas.api import InterestOut, ProfileOut, ProfilePatch, ZodiacOut


async def resolve_session(
    db: AsyncSession, settings: Settings, sid: str | None
) -> tuple[str, bool]:
    """Возвращает (session_id, создан_ли_новый). Невалидную cookie молча заменяем."""
    if sid:
        existing = await repo.get_session(db, sid)
        if existing:
            return existing.id, False
    new_id = str(uuid4())
    tz = settings.default_timezone
    await repo.create_session(db, new_id, today_in(tz), tz)
    await db.commit()
    return new_id, True


def profile_view(profile: Profile) -> ProfileOut:
    today = today_in(profile.timezone)
    age: int | None = None
    zodiac: ZodiacOut | None = None
    until: int | None = None
    if profile.birth_date:
        age = calculate_age(profile.birth_date, today)
        zodiac = ZodiacOut(**asdict(sign_for(profile.birth_date)))
        until = days_until_birthday(profile.birth_date, today)
    return ProfileOut(
        display_name=profile.display_name,
        birth_date=profile.birth_date,
        age=age,
        zodiac=zodiac,
        days_until_birthday=until,
        timezone=profile.timezone,
        news_lang=profile.news_lang,
        selected_date=profile.selected_date,
        today=today,
        tiles=profile.tile_layout,
    )


async def patch_profile(db: AsyncSession, sid: str, payload: ProfilePatch) -> ProfileOut:
    profile = await repo.get_profile(db, sid)
    tz = payload.timezone or profile.timezone
    zone(tz)  # валидация до записи
    today = today_in(tz)

    if payload.birth_date is not None:
        profile.birth_date = parse_birth_date(payload.birth_date, today)
    if payload.display_name is not None:
        profile.display_name = payload.display_name.strip() or "Гость"
    if payload.timezone is not None:
        profile.timezone = tz
    if payload.news_lang is not None:
        profile.news_lang = payload.news_lang
    if payload.selected_date is not None:
        profile.selected_date = payload.selected_date

    await db.commit()
    return profile_view(profile)


async def interests_view(db: AsyncSession, sid: str) -> list[InterestOut]:
    catalog = topics()
    deltas = {d.key: d.delta for d in await repo.list_deltas(db, sid) if d.key_type == "tag"}
    result: list[InterestOut] = []
    for row in await repo.list_interests(db, sid):
        topic = catalog.get(row.tag)
        delta = deltas.get(row.tag, 0.0)
        result.append(
            InterestOut(
                tag=row.tag,
                label=topic["label"] if topic else row.tag,
                emoji=topic["emoji"] if topic else "🏷️",
                priority=row.priority,
                delta=delta,
                effective=max(0.0, min(3.0, row.priority + delta)),
            )
        )
    return result


async def set_interests(db: AsyncSession, sid: str, tags: list[str]) -> list[InterestOut]:
    await repo.replace_interests(db, sid, validate_interests(tags))
    await db.commit()
    return await interests_view(db, sid)


async def set_layout(db: AsyncSession, sid: str, tiles: list[dict]) -> ProfileOut:
    profile = await repo.get_profile(db, sid)
    profile.tile_layout = tiles
    await db.commit()
    return profile_view(profile)


def selected_day(profile: Profile) -> date:
    return profile.selected_date
