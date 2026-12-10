from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_settings_dep, get_sid, set_session_cookie
from app.config import Settings
from app.db import SCHEMA_VERSION
from app.domain.adaptation import PARAM_RANGES, AdaptParams
from app.models import Source
from app.repositories import profiles as repo
from app.schemas.api import (
    BootstrapOut,
    InterestsPut,
    LayoutPatch,
    MetaOut,
    ParamsOut,
    ProfilePatch,
    ResetIn,
    SourceOut,
)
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
