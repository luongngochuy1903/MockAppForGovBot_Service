from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from . import config, db, seed
from .dues import router as dues_router
from .extras import router as extras_router
from .meetings import router as meetings_router
from .resolutions import router as resolutions_router
from .routes import router

try:
    from govbot.host import mount as mount_govbot
    from .govbot_routes import router as govbot_router
except ImportError:                                   # the app runs fine without the assistant
    mount_govbot = govbot_router = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    seed.run()
    yield


class NoCacheStatic(StaticFiles):
    """Always revalidate: the browser must never keep serving stale JS/CSS modules after an update."""

    async def get_response(self, path, scope):
        resp = await super().get_response(path, scope)
        resp.headers["Cache-Control"] = "no-cache"
        return resp


def create_app() -> FastAPI:
    app = FastAPI(title="Sổ tay Đảng viên điện tử", lifespan=lifespan)
    app.include_router(router)
    app.include_router(meetings_router)
    app.include_router(resolutions_router)
    app.include_router(extras_router)
    app.include_router(dues_router)

    @app.get("/health")
    def health():
        return {"ok": True}

    if mount_govbot:                                  # GovBot assistant widget (pip install dropin-govbot); optional
        app.include_router(govbot_router)             # /api/govbot/status and /token (talks to the GovBot gateway)
        mount_govbot(app)                             # must come before the catch-all "/" mount below
    app.mount("/", NoCacheStatic(directory=config.WEB_DIR, html=True), name="web")
    return app


app = create_app()
