import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .ai.llm import provider_info
from .config import get_settings
from .db import Base, SessionLocal, engine
from .routers import auth, challenges, insights, pilots, proposals, startups

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("innovex")
settings = get_settings()

@asynccontextmanager
async def lifespan(_app):
    try:
        Base.metadata.create_all(bind=engine)
        if settings.seed_demo:
            from .seed import seed

            with SessionLocal() as db:
                seed(db)
    except Exception as exc:  # another worker may be initialising the same database
        log.warning("Startup init skipped: %s", exc.__class__.__name__)
    log.info("INNOVEX ready — AI provider: %s", provider_info())
    yield


app = FastAPI(title="INNOVEX API", version="1.0.0", lifespan=lifespan,
              description="AI-Powered Innovation Discovery, Pilot & Procurement Platform")
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


@app.middleware("http")
async def security_headers(request: Request, call_next):
    resp = await call_next(request)
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "DENY")
    resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return resp


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    log.exception("Unhandled error on %s", request.url.path)
    return JSONResponse({"detail": "Internal server error"}, status_code=500)


for r in (auth.router, challenges.router, proposals.router, startups.router, pilots.router, insights.router):
    app.include_router(r)



@app.get("/api/health")
def health():
    return {"status": "ok", "ai": provider_info()}


# ---- serve the built React app (single deployable) ----
static_dir = os.path.abspath(settings.static_dir)
if os.path.isdir(static_dir) and os.path.exists(os.path.join(static_dir, "index.html")):
    assets = os.path.join(static_dir, "assets")
    if os.path.isdir(assets):
        app.mount("/assets", StaticFiles(directory=assets), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        if full_path.startswith("api/"):
            return JSONResponse({"detail": "Not found"}, status_code=404)
        candidate = os.path.abspath(os.path.join(static_dir, full_path))
        if full_path and candidate.startswith(static_dir) and os.path.isfile(candidate):
            return FileResponse(candidate)
        return FileResponse(os.path.join(static_dir, "index.html"))
