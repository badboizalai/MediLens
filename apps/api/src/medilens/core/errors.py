"""RFC 9457 problem+json errors. Types follow backend-engineer/references/error-catalog.md.

Responses never contain stack traces, SQL or PHI; unexpected errors are generic (SEC-AP-09).
"""

from http import HTTPStatus
from typing import Any

import structlog
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DataError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.routing import Match

PROBLEM_JSON = "application/problem+json"
TYPE_BASE = "https://medilens.app/errors/"
log = structlog.get_logger()


class AppError(Exception):
    status = 400
    code = "MEDILENS-400"
    slug = "bad-request"
    title = "Bad request"

    def __init__(self, detail: str = "") -> None:
        super().__init__(detail)
        self.detail = detail
        self.headers: dict[str, str] = {}
        self.extensions: dict[str, object] = {}  # RFC 9457 extension members


class NotFound(AppError):
    status = 404
    code = "MEDILENS-404"
    slug = "not-found"
    title = "Not found"


class Forbidden(AppError):
    status = 403
    code = "MEDILENS-403"
    slug = "forbidden"
    title = "Forbidden"


class Unauthorized(AppError):
    status = 401
    code = "MEDILENS-401"
    slug = "unauthorized"
    title = "Unauthorized"

    def __init__(self, detail: str = "", *, invalid_token: bool = False) -> None:
        super().__init__(detail)
        # RFC 6750 s3: error="invalid_token" only when a credential was presented and rejected.
        self.headers = {
            "WWW-Authenticate": 'Bearer error="invalid_token"' if invalid_token else "Bearer"
        }


def problem(
    request: Request,
    *,
    status: int,
    slug: str,
    title: str,
    detail: str = "",
    errors: list[dict[str, str]] | None = None,
    headers: dict[str, str] | None = None,
    extensions: dict[str, object] | None = None,
) -> JSONResponse:
    rid = getattr(request.state, "request_id", "")
    body: dict[str, object] = {
        "type": TYPE_BASE + slug,
        "title": title,
        "status": status,
        "detail": detail,
        "instance": request.url.path,
        "traceId": rid,
        **(extensions or {}),
    }
    if errors:
        body["errors"] = errors
    out = {**(headers or {}), **({"X-Request-ID": rid} if rid else {})}
    return JSONResponse(body, status_code=status, media_type=PROBLEM_JSON, headers=out or None)


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return problem(
        request,
        status=exc.status,
        slug=exc.slug,
        title=exc.title,
        detail=exc.detail,
        headers=exc.headers,
        extensions=exc.extensions,
    )


async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    # Only field path + error type: never echo submitted values (may be PHI).
    errors = [
        {"field": ".".join(str(p) for p in e["loc"][1:]) or str(e["loc"][0]), "code": e["type"]}
        for e in exc.errors()
    ]
    return problem(
        request,
        status=400,
        slug="validation",
        title="Request validation failed",
        detail="One or more fields are invalid.",
        errors=errors,
    )


_METHODS = ("GET", "HEAD", "POST", "PUT", "PATCH", "DELETE")


async def http_error_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """Framework 404/405 as problem+json. 405 Allow lists every route on the path, not just one."""
    headers = dict(exc.headers or {})
    if exc.status_code == 405:
        # Probe via public BaseRoute.matches: FastAPI nests included routers, so no flat walk.
        allowed = [
            m
            for m in _METHODS
            if any(
                r.matches({**request.scope, "method": m})[0] == Match.FULL
                for r in request.app.routes
            )
        ]
        headers["Allow"] = ", ".join(allowed)
    phrase = HTTPStatus(exc.status_code).phrase
    return problem(
        request,
        status=exc.status_code,
        slug=phrase.lower().replace(" ", "-"),
        title=phrase,
        headers=headers,
    )


def document_validation_as_400(app: FastAPI) -> None:
    """Replace FastAPI's default 422 "Validation Error" in OpenAPI with the 400 we really return.

    RFC 9457 does not fix the status; 400 is the existing contract (handler + tests), so the spec
    follows it. Endpoint-declared 422s (e.g. extraction confirm) are left alone.
    """
    build = app.openapi

    def openapi() -> dict[str, Any]:
        fresh = app.openapi_schema is None
        schema = build()
        if fresh:
            for item in schema.get("paths", {}).values():
                for op in item.values():
                    responses = op.get("responses", {})
                    if responses.get("422", {}).get("description") == "Validation Error":
                        del responses["422"]
                        responses.setdefault("400", {"description": "Validation failed"})
            for name in ("HTTPValidationError", "ValidationError"):
                schema.get("components", {}).get("schemas", {}).pop(name, None)
        return schema

    app.openapi = openapi  # type: ignore[method-assign]


async def db_data_error_handler(request: Request, exc: DataError) -> JSONResponse:
    """SQLSTATE class 22 (NUL byte in text, integer out of range): the input, not the server."""
    log.info("db_data_error", error_type=type(exc.orig).__name__)
    return problem(
        request,
        status=400,
        slug="validation",
        title="Request validation failed",
        detail="One or more values cannot be stored.",
    )


async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    log.error("unhandled_error", error_type=type(exc).__name__)
    return problem(
        request,
        status=500,
        slug="internal",
        title="Internal server error",
        detail="An unexpected error occurred.",
    )
