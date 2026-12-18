import logging
from contextlib import asynccontextmanager
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.api.routes import router
from app.config import ROOT
from app.core.jobs import stop_all
from app.models import init_db


@asynccontextmanager
async def lifespan(app):
    init_db()
    yield
    stop_all()


app = FastAPI(title="Sequoia", lifespan=lifespan)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)


@app.middleware("http")
async def local_only(request: Request, call_next):
    origin = request.headers.get("origin")
    if origin and urlsplit(origin).netloc != request.headers.get("host"):
        return JSONResponse({"detail": "Use Sequoia from the same local address."}, 403)
    if request.headers.get(
        "sec-fetch-site"
    ) == "cross-site" and request.url.path.startswith("/api/"):
        return JSONResponse({"detail": "Cross-site access denied."}, 403)
    try:
        response = await call_next(request)
    except Exception:
        logging.exception("Request failed")
        return JSONResponse(
            {
                "detail": "Local operation failed. Check storage and service logs, then retry."
            },
            500,
        )
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
        response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    return response


app.include_router(router)
dist = ROOT / "frontend" / "dist"
if dist.is_dir():
    app.mount("/assets", StaticFiles(directory=dist / "assets"))

    @app.get("/{path:path}", include_in_schema=False)
    def frontend(path: str):
        if path.startswith("api/"):
            return JSONResponse({"detail": "Unknown endpoint"}, 404)
        return FileResponse(
            dist / ("logo.jpeg" if path == "logo.jpeg" else "index.html")
        )
