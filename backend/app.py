from __future__ import annotations

import logging
import pathlib
import uuid

import orjson
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.routes import router as api_router
from backend.settings import get_settings


class ORJSONResponse(JSONResponse):
    def render(self, content) -> bytes:  # type: ignore[override]
        return orjson.dumps(content, option=orjson.OPT_NON_STR_KEYS)


def create_app() -> FastAPI:
    settings = get_settings()
    logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
    logger = logging.getLogger("prior-auth-provider")

    app = FastAPI(title="Prior Auth Provider", default_response_class=ORJSONResponse)
    api_app = FastAPI(title="Prior Auth Provider API", default_response_class=ORJSONResponse)
    api_app.include_router(api_router)
    app.mount("/api", api_app)

    origins = [o.strip() for o in settings.cors_allow_origins.split(",") if o.strip()]
    if origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["x-request-id"] = request_id
        return response

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):  # noqa: BLE001
        request_id = getattr(request.state, "request_id", None)
        logger.exception("Unhandled exception", extra={"request_id": request_id})
        return JSONResponse(status_code=500, content={"message": "Internal server error", "request_id": request_id})

    dist_dir = pathlib.Path(__file__).resolve().parents[1] / "frontend" / "dist"
    assets_dir = dist_dir / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir), html=False), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found")
        index = dist_dir / "index.html"
        if index.exists():
            return FileResponse(str(index))
        return JSONResponse(
            status_code=200,
            content={"message": "Frontend not built. Run `cd frontend && npm install && npm run build`."},
        )

    return app


app = create_app()


