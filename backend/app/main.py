import logging

from fastapi import FastAPI
from fastapi import Request

from app.api.auth import router as auth_router
from app.api.exchange_rate import router as exchange_rate_router
from app.api.health import router as health_router
from app.api.import_job import router as import_router
from app.api.listing import router as listing_router
from app.api.query import router as query_router
from app.api.spec import router as spec_router
from app.api.store import router as store_router
from app.api.user_admin import router as user_admin_router
from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.exceptions import register_exception_handlers
from app.core.middleware import RequestIdMiddleware
from app.core.middleware import get_request_id
from app.core.response import success_response
from app.services.auth_service import init_default_roles

logger = logging.getLogger(__name__)
settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.add_middleware(RequestIdMiddleware)
register_exception_handlers(app)
app.include_router(health_router, prefix=settings.api_prefix)
app.include_router(auth_router, prefix=settings.api_prefix)
app.include_router(store_router, prefix=settings.api_prefix)
app.include_router(user_admin_router, prefix=settings.api_prefix)
app.include_router(spec_router, prefix=settings.api_prefix)
app.include_router(listing_router, prefix=settings.api_prefix)
app.include_router(import_router, prefix=settings.api_prefix)
app.include_router(exchange_rate_router, prefix=settings.api_prefix)
app.include_router(query_router, prefix=settings.api_prefix)


@app.on_event("startup")
def startup_init_rbac_roles() -> None:
    db = SessionLocal()
    try:
        init_default_roles(db)
    except Exception as exc:
        logger.warning("RBAC role initialization skipped: %s", exc)
    finally:
        db.close()


@app.get("/health", summary="Liveness Check", include_in_schema=False)
async def health_liveness(request: Request) -> dict:
    return success_response(
        data={"status": "success"},
        request_id=get_request_id(request),
    )
