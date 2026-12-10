import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.config import Settings, get_settings
from app.db import Database
from app.domain.errors import DomainError
from app.repositories import news as news_repo
from app.seed import seed_sources
from app.services import news as news_svc

STATIC_DIR = Path(__file__).resolve().parent / "static"

PLACEHOLDER = """<!doctype html>
<html lang="ru">
<meta charset="utf-8">
<title>Личный кабинет</title>
<body style="font-family:system-ui;background:#0b1120;color:#e2e8f0;padding:48px">
  <h1>Фронтенд не собран</h1>
  <p>Выполните <code>make ui</code>, затем перезапустите сервер.</p>
  <p>
    API доступно: <a style="color:#a78bfa" href="/docs">/docs</a>,
    <a style="color:#a78bfa" href="/api/health">/api/health</a>
  </p>
</body>
</html>"""


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        db = Database(settings.database_url)
        await db.create_all()
        app.state.db = db

        try:
            async for session in db.session():
                seeded = await seed_sources(session)
                if seeded:
                    logging.getLogger(__name__).info("Seeded %d sources", seeded)

                # Сидирование новостей
                count = await news_repo.count_articles(session)
                if count == 0:
                    stats = await news_svc.fetch_and_cache(session, mode=settings.news_mode)
                    logging.getLogger(__name__).info("Seeded news: %s", stats)
                break
        except Exception as exc:
            logging.getLogger(__name__).exception("Lifespan error: %s", exc)

        yield
        await db.dispose()

    app = FastAPI(title=settings.app_name, version=settings.version, lifespan=lifespan)
    app.state.settings = settings

    @app.exception_handler(DomainError)
    async def domain_error_handler(_: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": {"code": exc.code, "message": exc.message, "field": exc.field}},
        )

    app.include_router(router)

    assets = STATIC_DIR / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=assets), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa(full_path: str) -> Response:
        if full_path.startswith("api/"):
            return JSONResponse({"detail": "Not found"}, status_code=404)
        candidate = STATIC_DIR / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        index = STATIC_DIR / "index.html"
        if index.is_file():
            return FileResponse(index)
        return HTMLResponse(PLACEHOLDER, status_code=200)

    return app


app = create_app()
