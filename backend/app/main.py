from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import (
    ALLOWED_ORIGINS,
    ALLOWED_ORIGIN_REGEX,
    ASSETS_DIR,
    FRONTEND_DIST_DIR,
    IS_VERCEL,
    JWT_SECRET,
)
from app.core.exceptions import DomainError
from app.db.database import create_connection, ensure_initialized
from app.routers import admin, actors, auth, directors, genres, movies, reviews, watchlist

logger = logging.getLogger("framevault")


def initialize_database() -> None:
    if IS_VERCEL and JWT_SECRET == "framevault-dev-secret-key-change-in-prod":
        logger.warning("FRAMEVAULT_SECRET is not set; using default development JWT secret.")
    conn = create_connection()
    try:
        ensure_initialized(conn)
    finally:
        conn.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    initialize_database()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="FrameVault API",
        description="Python FastAPI backend for FrameVault movie catalog, reviews, and watchlists.",
        version="2.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_ORIGINS,
        allow_origin_regex=ALLOWED_ORIGIN_REGEX,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(DomainError)
    async def domain_error_handler(_request: Request, exc: DomainError):
        return JSONResponse(status_code=exc.status_code, content={"message": exc.message})

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception):
        logger.exception("Unhandled server exception: %s", exc)
        return JSONResponse(status_code=500, content={"message": "Internal server error"})

    # Register API routers
    app.include_router(auth.router)
    app.include_router(admin.router)
    app.include_router(movies.router)
    app.include_router(actors.router)
    app.include_router(directors.router)
    app.include_router(genres.router)
    app.include_router(reviews.router)
    app.include_router(watchlist.router)

    @app.get("/api/health")
    def health_check():
        return {"status": "ok", "service": "framevault-python"}

    # Mount local poster & actor image assets
    if ASSETS_DIR.exists():
        app.mount("/assets", StaticFiles(directory=str(ASSETS_DIR)), name="assets")

    # Mount Vite frontend build assets & SPA fallback if built
    if FRONTEND_DIST_DIR.exists():
        vite_assets = FRONTEND_DIST_DIR / "app-assets"
        if vite_assets.exists():
            app.mount("/app-assets", StaticFiles(directory=str(vite_assets)), name="app-assets")

        @app.get("/{full_path:path}")
        async def serve_spa(full_path: str):
            if full_path.startswith("api/") or full_path.startswith("assets/"):
                return JSONResponse(status_code=404, content={"message": "Not found"})
            dist_root = FRONTEND_DIST_DIR.resolve()
            candidate = (dist_root / full_path).resolve()
            if full_path and candidate.is_relative_to(dist_root) and candidate.is_file():
                return FileResponse(str(candidate))
            index_file = dist_root / "index.html"
            if index_file.is_file():
                return FileResponse(str(index_file))
            return JSONResponse(status_code=404, content={"message": "Frontend not built"})

    return app


app = create_app()
