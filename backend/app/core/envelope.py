"""Standard response envelope (TIS-001 Part 6.2).

Every JSON response the API returns is:

    {"success": true,  "data": {...}, "meta": {"request_id": ..., "timestamp": ...}, "error": null}
    {"success": false, "data": null,  "meta": {"request_id": ...},
     "error": {"code": "PERMISSION_DENIED", "message": "..."}}

The wrapping happens once, in middleware, so individual endpoints keep
returning plain payloads and cannot drift from the contract.
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.exceptions import DomainError, Forbidden, Unauthorized

UNWRAPPED_PATHS = {"/openapi.json", "/docs", "/redoc", "/docs/oauth2-redirect"}

HTTP_ERROR_CODES = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "PERMISSION_DENIED",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    409: "CONFLICT",
    422: "VALIDATION_ERROR",
    429: "RATE_LIMITED",
}


def request_id_of(request: Request) -> str:
    return getattr(request.state, "request_id", "") or str(uuid.uuid4())


def meta(request: Request, timestamp: bool = True) -> dict:
    payload = {"request_id": request_id_of(request)}
    if timestamp:
        payload["timestamp"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    return payload


def success_envelope(request: Request, data) -> dict:
    return {"success": True, "data": data, "meta": meta(request), "error": None}


def error_envelope(
    request: Request, code: str, message: str, details=None, *, timestamp: bool = True
) -> dict:
    error = {"code": code, "message": message}
    if details not in (None, {}, []):
        error["details"] = details
    return {
        "success": False,
        "data": None,
        "meta": meta(request, timestamp=timestamp),
        "error": error,
    }


class ResponseEnvelopeMiddleware(BaseHTTPMiddleware):
    """Wrap plain JSON payloads into the standard envelope."""

    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id

        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id

        content_type = response.headers.get("content-type", "")
        if request.url.path in UNWRAPPED_PATHS or "application/json" not in content_type:
            return response

        raw = b"".join([chunk async for chunk in response.body_iterator])
        try:
            payload = json.loads(raw) if raw else None
        except ValueError:
            payload = None

        if isinstance(payload, dict) and "success" in payload:
            wrapped = payload
        elif response.status_code < 400:
            wrapped = success_envelope(request, payload)
        else:
            code = HTTP_ERROR_CODES.get(response.status_code, "HTTP_ERROR")
            message = "The request could not be completed."
            if isinstance(payload, dict):
                message = str(payload.get("detail") or payload.get("message") or message)
            wrapped = error_envelope(request, code, message)

        headers = {
            key: value
            for key, value in response.headers.items()
            if key.lower() not in {"content-length", "content-type"}
        }
        return Response(
            content=json.dumps(wrapped, default=str),
            status_code=response.status_code,
            headers=headers,
            media_type="application/json",
        )


def install_error_handlers(app: FastAPI) -> None:
    def _audit_denial(request: Request, exc: DomainError) -> None:
        """TIS-001 Part 14.5: failed access attempts and permission changes are recorded."""
        from app.modules.audit import service as audit_service

        principal = getattr(request.state, "principal", None)
        audit_service.record_security_event(
            event_type="security.access_denied",
            summary=f"{request.method} {request.url.path} refused: {exc.message}",
            payload={
                "method": request.method,
                "path": request.url.path,
                "code": exc.code,
                "details": exc.details,
            },
            actor_user_id=getattr(principal, "user_id", None),
            tenant_id=getattr(principal, "tenant_id", None),
        )

    @app.exception_handler(Forbidden)
    async def _forbidden(request: Request, exc: Forbidden) -> JSONResponse:
        _audit_denial(request, exc)
        return JSONResponse(
            status_code=exc.status_code,
            content=error_envelope(request, exc.code.upper(), exc.message, exc.details),
        )

    @app.exception_handler(Unauthorized)
    async def _unauthorized(request: Request, exc: Unauthorized) -> JSONResponse:
        _audit_denial(request, exc)
        return JSONResponse(
            status_code=exc.status_code,
            content=error_envelope(request, exc.code.upper(), exc.message, exc.details),
        )

    @app.exception_handler(DomainError)
    async def _domain_error(request: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=error_envelope(request, exc.code.upper(), exc.message, exc.details),
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=error_envelope(
                request,
                "VALIDATION_ERROR",
                "The request payload failed validation.",
                {"errors": json.loads(json.dumps(exc.errors(), default=str))},
            ),
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = HTTP_ERROR_CODES.get(exc.status_code, "HTTP_ERROR")
        return JSONResponse(
            status_code=exc.status_code,
            content=error_envelope(request, code, str(exc.detail)),
            headers=getattr(exc, "headers", None),
        )

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content=error_envelope(
                request, "INTERNAL_ERROR", "The request failed unexpectedly."
            ),
        )
