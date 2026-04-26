from fastapi import APIRouter, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.core.cache import get_redis_client
from app.core.database import engine
from app.core.middleware import get_request_id
from app.core.response import error_response, success_response

router = APIRouter(tags=["system"])


@router.get("/health", summary="Health Check")
async def health(request: Request) -> dict:
    return success_response(
        data={"status": "success"},
        request_id=get_request_id(request),
    )


def _check_mysql() -> bool:
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return True


def _check_redis() -> bool:
    client = get_redis_client()
    try:
        client.ping()
    finally:
        client.close()
    return True


@router.get("/readiness", summary="Readiness Check")
async def readiness(
    request: Request,
    check_dependencies: bool = Query(default=False),
) -> dict:
    dependencies = {"mysql": "skipped", "redis": "skipped"}
    if not check_dependencies:
        return success_response(
            data={"status": "ready", "dependencies": dependencies},
            request_id=get_request_id(request),
        )

    ready = True
    try:
        _check_mysql()
        dependencies["mysql"] = "up"
    except Exception:
        dependencies["mysql"] = "down"
        ready = False

    try:
        _check_redis()
        dependencies["redis"] = "up"
    except Exception:
        dependencies["redis"] = "down"
        ready = False

    request_id = get_request_id(request)
    if ready:
        return success_response(
            data={"status": "ready", "dependencies": dependencies},
            request_id=request_id,
        )

    return JSONResponse(
        status_code=503,
        content=error_response(
            code=50300,
            message="service not ready",
            request_id=request_id,
            data={"status": "not_ready", "dependencies": dependencies},
        ),
    )
