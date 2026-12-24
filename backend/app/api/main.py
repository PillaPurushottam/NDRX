"""FastAPI application for the NDR Rescue platform."""

from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ..config import settings
from ..services.reminder_scheduler import start_scheduler, stop_scheduler
from .middleware.auth import ApiKeyMiddleware
from .routes import eval as eval_routes
from .routes import ndr as ndr_routes
from .routes import conversations as conv_routes
from .routes import gnani as gnani_routes
from .routes import brands as brands_routes
from .routes import calls as calls_routes


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    start_scheduler()
    yield
    # Shutdown
    stop_scheduler()


is_production = settings.app_env.lower() == "production"
app = FastAPI(
    title="Dellivery NDR Rescue",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None if is_production else "/docs",
    redoc_url=None if is_production else "/redoc",
    openapi_url=None if is_production else "/openapi.json",
)

cors_origins = [origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-API-Key"],
)

app.add_middleware(ApiKeyMiddleware)

app.include_router(eval_routes.router, prefix="/api/eval", tags=["eval"])
app.include_router(ndr_routes.router, prefix="/api", tags=["ndr"])
app.include_router(conv_routes.router, prefix="/api", tags=["conversations"])
app.include_router(gnani_routes.router, prefix="/api", tags=["gnani"])
app.include_router(brands_routes.router, prefix="/api", tags=["brands"])
app.include_router(calls_routes.router, prefix="/api", tags=["calls"])

@app.get("/health")
def health():
    return {"status": "ok", "auth_required": bool(settings.api_key)}


# Keep API and health routes ahead of this catch-all static app mount.
frontend_dist = Path(__file__).resolve().parents[3] / "frontend" / "dist"
if frontend_dist.is_dir():
    from starlette.datastructures import Headers
    from starlette.exceptions import HTTPException as StarletteHTTPException
    from fastapi.staticfiles import StaticFiles

    class SpaStaticFiles(StaticFiles):
        """Serve the React entry point for browser-side routes on refresh."""

        async def get_response(self, path: str, scope):
            try:
                return await super().get_response(path, scope)
            except StarletteHTTPException as exc:
                first_segment = path.split("/", 1)[0]
                accepts_html = "text/html" in Headers(scope=scope).get("accept", "")
                if exc.status_code != 404 or first_segment in {"api", "health"} or not accepts_html:
                    raise
                return await super().get_response("index.html", scope)

    app.mount("/", SpaStaticFiles(directory=frontend_dist, html=True), name="frontend")
