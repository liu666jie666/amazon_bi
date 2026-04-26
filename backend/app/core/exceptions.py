import logging

from fastapi.encoders import jsonable_encoder
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.middleware import get_request_id
from app.core.response import error_response

logger = logging.getLogger(__name__)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        request_id = get_request_id(request)
        message = str(exc.detail) if exc.detail else "http error"
        if exc.status_code == 404 and message == "Not Found":
            message = "not found"
        return JSONResponse(
            status_code=exc.status_code,
            content=error_response(
                code=exc.status_code * 100,
                message=message,
                request_id=request_id,
            ),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_exception(request: Request, exc: RequestValidationError) -> JSONResponse:
        request_id = get_request_id(request)
        encoded_errors = jsonable_encoder(exc.errors())
        return JSONResponse(
            status_code=422,
            content=error_response(
                code=42200,
                message="validation error",
                request_id=request_id,
                data={"errors": encoded_errors},
            ),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_exception(request: Request, exc: Exception) -> JSONResponse:
        request_id = get_request_id(request)
        logger.exception("Unhandled application error", exc_info=exc)
        return JSONResponse(
            status_code=500,
            content=error_response(
                code=50000,
                message="internal server error",
                request_id=request_id,
            ),
        )
