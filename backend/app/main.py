"""FastAPI application entry point.

Startup sequence (lifespan):
  1. Ensure the data directory exists.
  2. Create all database tables (idempotent).
  3. Seed sample projects if the table is empty.

Middleware stack (outermost → innermost):
  security_headers → CORSMiddleware → rate-limiter → routes
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from .config import settings
from .database import Base, SessionLocal, engine
from .models import Project  # noqa: F401 — registers model with Base metadata
from .routers import projects as projects_router
from .security import limiter, security_headers_middleware
from .services.seed import seed_sample_projects


# ── Lifespan ───────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    settings.db_path.parent.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_sample_projects(db)
    finally:
        db.close()

    yield  # ← application runs here

    # Shutdown (engine disposal is handled by SQLAlchemy's GC)


# ── Application ────────────────────────────────────────────────────────────────

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Local, read-only web dashboard for managing and visualising software projects.",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# Rate-limiter state and error handler
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS — allow the configured origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Accept", "Authorization"],
)

# Security headers on every response
app.middleware("http")(security_headers_middleware)

# ── API routes ─────────────────────────────────────────────────────────────────

app.include_router(projects_router.router)


@app.get("/api/health", tags=["system"], summary="Health check")
async def health():
    db = SessionLocal()
    try:
        count = db.query(Project).count()
    finally:
        db.close()
    return JSONResponse({
        "status": "ok",
        "version": settings.app_version,
        "db": str(settings.db_path),
        "project_count": count,
    })


# ── Static dashboard ───────────────────────────────────────────────────────────
# Must be mounted AFTER all API routes so that prefix-matched API paths
# (e.g. /api/...) are resolved before the catch-all static mount.

_STATIC_DIR = Path(__file__).parent.parent / "static"
if _STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=str(_STATIC_DIR), html=True), name="static")
