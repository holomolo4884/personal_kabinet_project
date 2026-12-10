import uuid
from collections.abc import AsyncIterator

from fastapi import Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.db import Database
from app.services.profile import resolve_session


def get_settings_dep(request: Request) -> Settings:
    return request.app.state.settings  # type: ignore[no-any-return]


def set_session_cookie(response: Response, settings: Settings, sid: str) -> None:
    response.set_cookie(
        settings.session_cookie,
        sid,
        max_age=settings.session_ttl_days * 86400,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        path="/",
    )


async def get_db(request: Request) -> AsyncIterator[AsyncSession]:
    db: Database = request.app.state.db
    async for session in db.session():
        yield session


async def get_sid(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
) -> str:
    sid, created = await resolve_session(db, settings, request.cookies.get(settings.session_cookie))
    if created:
        set_session_cookie(response, settings, sid)
    return sid


async def get_current_user(request: Request) -> str:
    """Получает user_id из сессии или создаёт новый."""
    user_id = request.cookies.get("user_id")
    if not user_id:
        user_id = str(uuid.uuid4())
    return user_id
