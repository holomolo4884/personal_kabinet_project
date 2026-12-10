from datetime import timedelta

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_settings_dep, get_sid, set_session_cookie
from app.config import Settings
from app.db import SCHEMA_VERSION
from app.domain.adaptation import PARAM_RANGES, AdaptParams
from app.domain.dates import parse_day, today_in
from app.models import Source
from app.repositories import news as news_repo
from app.repositories import profiles as repo
from app.schemas.api import (
    BootstrapOut,
    FunDrawIn,
    HabitCreate,
    HabitLogPut,
    HabitPatch,
    InterestsPut,
    LayoutPatch,
    MetaOut,
    ParamsOut,
    ProfilePatch,
    ReorderIn,
    ResetIn,
    SignalIn,
    SourceOut,
)
from app.services import entertainment as fun_svc
from app.services import habits as habits_svc
from app.services import news as news_svc
from app.services import profile as svc

router = APIRouter(prefix="/api")

DISCLAIMERS = {
    "entertainment": (
        "Гороскоп, карта Таро и установка дня — развлекательные элементы. "
        "Тексты генерируются локально и не являются прогнозом или рекомендацией."
    ),
    "news": (
        "Новости — реальные публикации из RSS-лент источников: заголовок, анонс, "
        "ссылка на оригинал. При недоступности источника показываем сохранённый "
        "снапшот с датой снятия и явной пометкой."
    ),
    "privacy": (
        "Публичное демо: состояние привязано к cookie вашего браузера. "
        "Не вводите реальные персональные данные."
    ),
}


def _meta(settings: Settings) -> MetaOut:
    return MetaOut(
        app_name=settings.app_name,
        version=settings.version,
        news_mode=settings.news_mode,
        schema_version=SCHEMA_VERSION,
        disclaimers=DISCLAIMERS,
        demo=settings.seed_demo,
    )


async def _bootstrap_payload(db: AsyncSession, settings: Settings, sid: str) -> BootstrapOut:
    profile = await repo.get_profile(db, sid)
    params = await repo.get_params(db, sid)
    sources = list(await db.scalars(select(Source).order_by(Source.id)))
    return BootstrapOut(
        profile=svc.profile_view(profile),
        interests=await svc.interests_view(db, sid),
        params=ParamsOut(
            values={k: getattr(params, k) for k in AdaptParams().as_dict()},
            ranges=PARAM_RANGES,
        ),
        sources=[
            SourceOut(
                id=s.id,
                name=s.name,
                lang=s.lang,
                tags=s.tags,
                enabled=s.enabled,
                last_status=s.last_status,
                last_error=s.last_error,
                last_fetch_at=s.last_fetch_at,
            )
            for s in sources
        ],
        meta=_meta(settings),
    )


@router.get("/health")
async def health(settings: Settings = Depends(get_settings_dep)) -> dict[str, str]:
    return {"status": "ok", "version": settings.version, "news_mode": settings.news_mode}


@router.get("/bootstrap", response_model=BootstrapOut)
async def bootstrap(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
) -> BootstrapOut:
    sid, created = await svc.resolve_session(
        db, settings, request.cookies.get(settings.session_cookie)
    )
    if created:
        set_session_cookie(response, settings, sid)
    return await _bootstrap_payload(db, settings, sid)


@router.patch("/profile")
async def patch_profile(
    payload: ProfilePatch,
    sid: str = Depends(get_sid),
    db: AsyncSession = Depends(get_db),
) -> dict:
    return {"profile": (await svc.patch_profile(db, sid, payload)).model_dump(mode="json")}


@router.put("/interests")
async def put_interests(
    payload: InterestsPut,
    sid: str = Depends(get_sid),
    db: AsyncSession = Depends(get_db),
) -> dict:
    interests = await svc.set_interests(db, sid, payload.tags)
    return {"interests": [i.model_dump() for i in interests]}


@router.patch("/layout")
async def patch_layout(
    payload: LayoutPatch,
    sid: str = Depends(get_sid),
    db: AsyncSession = Depends(get_db),
) -> dict:
    return {"profile": (await svc.set_layout(db, sid, payload.tiles)).model_dump(mode="json")}


@router.post("/session/reset", response_model=BootstrapOut)
async def reset(
    payload: ResetIn,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
) -> BootstrapOut:
    sid = request.cookies.get(settings.session_cookie)
    if sid:
        await repo.reset_state(db, sid, payload.scope)
        await db.commit()
    reuse = None if payload.scope == "all" else sid
    new_sid, _ = await svc.resolve_session(db, settings, reuse)
    set_session_cookie(response, settings, new_sid)
    return await _bootstrap_payload(db, settings, new_sid)


@router.get("/day")
async def get_day(
    date: str | None = None,
    sid: str = Depends(get_sid),
    db: AsyncSession = Depends(get_db),
) -> dict:
    profile = await repo.get_profile(db, sid)
    today = today_in(profile.timezone)
    day = parse_day(date, profile.selected_date)
    return (await habits_svc.build_day(db, sid, day, today)).model_dump(mode="json")


@router.get("/history")
async def get_history(
    date_from: str | None = None,
    date_to: str | None = None,
    sid: str = Depends(get_sid),
    db: AsyncSession = Depends(get_db),
) -> dict:
    profile = await repo.get_profile(db, sid)
    today = today_in(profile.timezone)
    to = parse_day(date_to, profile.selected_date)
    default_from = to - timedelta(days=habits_svc.DEFAULT_HISTORY_DAYS - 1)
    start = parse_day(date_from, default_from)
    return (await habits_svc.build_history(db, sid, start, to, today)).model_dump(mode="json")


@router.post("/habits")
async def create_habit(
    payload: HabitCreate,
    sid: str = Depends(get_sid),
    db: AsyncSession = Depends(get_db),
) -> dict:
    return {"id": await habits_svc.create_habit(db, sid, payload)}


@router.post("/habits/reorder")
async def reorder_habits(
    payload: ReorderIn,
    sid: str = Depends(get_sid),
    db: AsyncSession = Depends(get_db),
) -> dict:
    await habits_svc.reorder_habits(db, sid, payload.ids)
    return {"ok": True}


@router.patch("/habits/{habit_id}")
async def patch_habit(
    habit_id: int,
    payload: HabitPatch,
    sid: str = Depends(get_sid),
    db: AsyncSession = Depends(get_db),
) -> dict:
    await habits_svc.patch_habit(db, sid, habit_id, payload)
    return {"ok": True}


@router.delete("/habits/{habit_id}")
async def delete_habit(
    habit_id: int,
    sid: str = Depends(get_sid),
    db: AsyncSession = Depends(get_db),
) -> dict:
    await habits_svc.delete_habit(db, sid, habit_id)
    return {"ok": True}


@router.put("/habits/{habit_id}/log")
async def put_habit_log(
    habit_id: int,
    payload: HabitLogPut,
    sid: str = Depends(get_sid),
    db: AsyncSession = Depends(get_db),
) -> dict:
    profile = await repo.get_profile(db, sid)
    today = today_in(profile.timezone)
    day = await habits_svc.set_log(db, sid, habit_id, payload.date, payload.done, today)
    return day.model_dump(mode="json")


@router.get("/news")
async def get_news(
    sid: str = Depends(get_sid),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Возвращает ранжированные новости с объяснениями."""
    interests_list = await repo.list_interests(db, sid)
    interests = {i.tag for i in interests_list}
    articles = await news_svc.list_news(db, sid=sid, interests=interests, lang="ru", limit=20)
    return {"articles": articles, "interests_used": list(interests)}


@router.get("/sources")
async def get_sources(db: AsyncSession = Depends(get_db)) -> dict:
    """Статус источников для UI."""
    sources = await news_repo.list_sources(db)
    return {
        "sources": [
            {
                "id": s.id,
                "name": s.name,
                "url": s.url,
                "enabled": s.enabled,
                "political": s.political,
                "last_status": s.last_status,
                "last_error": s.last_error,
                "last_fetch_at": s.last_fetch_at.isoformat() if s.last_fetch_at else None,
            }
            for s in sources
        ]
    }


@router.post("/news/refresh")
async def refresh_news(
    sid: str = Depends(get_sid),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
) -> dict:
    """Принудительное обновление кэша новостей."""
    stats = await news_svc.fetch_and_cache(db, mode=settings.news_mode)
    await db.commit()
    return dict(stats)


@router.post("/news/{article_id}/signal")
async def signal_news(
    article_id: int,
    payload: SignalIn,
    session: AsyncSession = Depends(get_db),
    sid: str = Depends(get_sid),
) -> dict:
    """Принимает сигнал "interesting" или "not_interesting" и обновляет веса."""
    await news_svc.apply_signal(session, sid, article_id, payload.signal)
    return {"ok": True}


@router.get("/adaptation/events")
async def adaptation_events(
    sid: str = Depends(get_sid),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Возвращает журнал событий адаптации (что и почему изменилось)."""
    from app.models import AdaptEvent
    
    stmt = (
        select(AdaptEvent)
        .where(AdaptEvent.session_id == sid)
        .order_by(AdaptEvent.created_at.desc())
        .limit(20)
    )
    events = list(await db.scalars(stmt))
    return {
        "events": [
            {
                "id": e.id,
                "signal": e.signal,
                "article_title": e.article_title,
                "changes": e.changes,
                "reason": e.reason,
                "created_at": e.created_at.isoformat(),
            }
            for e in events
        ]
    }


@router.get("/fun/day")
async def fun_day(
    date: str | None = None,
    sid: str = Depends(get_sid),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Гороскоп, установка дня и сохранённые результаты Таро/кубика для дня."""
    profile = await repo.get_profile(db, sid)
    today = today_in(profile.timezone)
    day = parse_day(date, profile.selected_date)
    return (await fun_svc.build_day(db, sid, day, today)).model_dump(mode="json")


@router.post("/fun/draw")
async def fun_draw(
    payload: FunDrawIn,
    sid: str = Depends(get_sid),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Явное действие: вытаскивание карты или бросок кубика (сохраняется на день)."""
    profile = await repo.get_profile(db, sid)
    today = today_in(profile.timezone)
    # Pydantic уже валидировал дату — parse_day здесь только для строк query-параметров.
    day = payload.date if payload.date is not None else profile.selected_date
    return (await fun_svc.draw(db, sid, payload.kind, day, today)).model_dump(mode="json")
