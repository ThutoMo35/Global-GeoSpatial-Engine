import logging
from typing import Any
from uuid import uuid4

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("gge.api")


def request_id_for(request: Request) -> str:
    return getattr(request.state, "request_id", str(uuid4()))


def error_response(
    request: Request,
    *,
    status_code: int,
    code: str,
    message: str,
    details: list[dict[str, Any]] | None = None,
) -> JSONResponse:
    request_id = request_id_for(request)
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "request_id": request_id,
                "details": details or [],
            }
        },
        headers={"X-Request-ID": request_id},
    )


async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    safe_messages = {
        400: "The request could not be processed.",
        401: "Authentication is required.",
        403: "You are not permitted to perform this action.",
        404: "The requested resource was not found.",
        409: "The request conflicts with the current resource state.",
        413: "The request is too large.",
        429: "Too many requests. Please try again later.",
    }
    message = safe_messages.get(exc.status_code, "The request could not be processed.")
    return error_response(
        request,
        status_code=exc.status_code,
        code=f"HTTP_{exc.status_code}",
        message=message,
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # Never echo rejected input: it may contain personal or sensitive information.
    details = [
        {
            "location": [str(part) for part in error.get("loc", [])],
            "type": str(error.get("type", "validation_error")),
            "message": str(error.get("msg", "Invalid value")),
        }
        for error in exc.errors()
    ]
    return error_response(
        request,
        status_code=422,
        code="VALIDATION_ERROR",
        message="The request could not be validated.",
        details=details,
    )


async def unhandled_exception_handler(request: Request, exc: Exception):
    request_id = request_id_for(request)
    logger.exception(
        "Unhandled API exception request_id=%s method=%s path=%s exception_type=%s",
        request_id,
        request.method,
        request.url.path,
        type(exc).__name__,
    )
    return error_response(
        request,
        status_code=500,
        code="INTERNAL_ERROR",
        message="An unexpected error occurred. Provide the request ID when contacting support.",
    )
