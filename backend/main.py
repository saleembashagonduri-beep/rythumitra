import asyncio
import os
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import parse_qsl, urlencode

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from database import AsyncSessionLocal, BASE_DIR, init_db
from routers import (
    admin_router,
    assistant_calendar_community,
    auth_router,
    dashboard_farms,
    diagnostics_weather_markets,
)
from seed import seed_database

_db_ready = False
_db_lock = asyncio.Lock()


async def ensure_initialized():
    global _db_ready
    if _db_ready:
        return
    async with _db_lock:
        if _db_ready:
            return
        await init_db()
        async with AsyncSessionLocal() as session:
            await seed_database(session)
        _db_ready = True


@asynccontextmanager
async def lifespan(app: FastAPI):
    await ensure_initialized()
    yield


app = FastAPI(
    title="Rythu Mitra Platform API",
    version="1.0.0",
    description="Backend API and SQLite/PostgreSQL persistence layer for the Rythu Mitra agriculture intelligence platform.",
    lifespan=lifespan,
)


@app.middleware("http")
async def ensure_db_middleware(request: Request, call_next):
    if not _db_ready and request.url.path.startswith("/api/"):
        await ensure_initialized()
    return await call_next(request)


extra_origins = [o.strip() for o in os.getenv("FRONTEND_ORIGINS", "").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        *extra_origins,
    ],
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class VercelRewritePathMiddleware:
    """Restore original /api/... or /uploads/... path when Vercel rewrites to /api/index."""

    def __init__(self, asgi_app):
        self.asgi_app = asgi_app

    async def __call__(self, scope, receive, send):
        if scope.get("type") == "http":
            raw_qs = scope.get("query_string", b"")
            restored_path = None
            updated_scope = None

            if b"__rm_path=" in raw_qs:
                pairs = parse_qsl(raw_qs.decode("latin-1"), keep_blank_values=True)
                filtered = []
                for k, v in pairs:
                    if k == "__rm_path" and restored_path is None:
                        restored_path = v
                    else:
                        filtered.append((k, v))
                updated_scope = dict(scope)
                updated_scope["query_string"] = urlencode(filtered).encode("latin-1")

            current_path = scope.get("path", "")
            if restored_path and restored_path.startswith(("/api/", "/uploads/")) and current_path != restored_path:
                if updated_scope is None:
                    updated_scope = dict(scope)
                updated_scope["path"] = restored_path
                updated_scope["raw_path"] = restored_path.encode("latin-1")
                updated_scope["root_path"] = ""
            elif current_path in ("", "/", "/api/index", "/api/index.py"):
                headers = dict(scope.get("headers") or [])
                for hdr in (b"x-invoke-path", b"x-matched-path", b"x-forwarded-uri", b"x-original-uri"):
                    val = headers.get(hdr)
                    if val:
                        candidate = val.decode("latin-1").split("?", 1)[0]
                        if candidate.startswith(("/api/", "/uploads/")) and candidate not in (
                            "/api/index",
                            "/api/index.py",
                        ):
                            restored_path = candidate
                            break
                if restored_path:
                    if updated_scope is None:
                        updated_scope = dict(scope)
                    updated_scope["path"] = restored_path
                    updated_scope["raw_path"] = restored_path.encode("latin-1")
                    updated_scope["root_path"] = ""

            if updated_scope is not None:
                scope = updated_scope

        await self.asgi_app(scope, receive, send)


app.add_middleware(VercelRewritePathMiddleware)

uploads_dir = Path("/tmp/uploads") if os.getenv("VERCEL") else (Path(BASE_DIR) / "uploads")
uploads_dir.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(uploads_dir)), name="uploads")

app.include_router(auth_router.router)
app.include_router(dashboard_farms.router)
app.include_router(diagnostics_weather_markets.router)
app.include_router(assistant_calendar_community.router)
app.include_router(admin_router.router)


@app.get("/api/v1/health")
async def health_check():
    return {"status": "ok", "service": "rythu-mitra-api"}


# Serve built production frontend locally (Vercel CDN handles static files in cloud deployments)
frontend_dist = Path(BASE_DIR).parent / "frontend" / "dist"
if not os.getenv("VERCEL") and frontend_dist.exists():
    assets_dir = frontend_dist / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="frontend-assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        if full_path.startswith("api/") or full_path.startswith("uploads/"):
            raise HTTPException(status_code=404, detail="Not found")
        candidate = frontend_dist / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(frontend_dist / "index.html")
