"""FarmTwin FastAPI application (M01–M22).

M01 authentication/user management, M02 robot/device management, M03 main
dashboard, M04 soil monitoring, M05 environmental monitoring, M06 robot
movement and control, and M07 GPS tracking and farm mapping endpoints are
mounted, with M08–M10 and M12–M22 extended API coverage also mounted.
"""

from __future__ import annotations

import logging
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.logging import configure_logging
from app.modules.m01_auth.router import router as m01_router
from app.modules.m02_devices.router import router as m02_router
from app.modules.m03_dashboard.router import router as m03_router
from app.modules.m04_soil.router import router as m04_router
from app.modules.m05_environment.router import router as m05_router
from app.modules.m06_movement.router import router as m06_router
from app.modules.m07_location.router import router as m07_router
from app.modules.m11_digital_twin.router import router as m11_router
from app.modules.extended.router import router as extended_router
from app.services import movement_transport
from app.services.mqtt_service import MQTTService

logger = logging.getLogger("farmtwin.api")
_mqtt_service: MQTTService | None = None

_HTTP_ERROR_MAP = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    413: "payload_too_large",
    422: "validation_error",
    429: "rate_limited",
}


def _validation_errors(exc: RequestValidationError) -> list[dict[str, str]]:
    errors: list[dict[str, str]] = []
    for item in exc.errors():
        location = [str(part) for part in item.get("loc", ()) if part not in ("body",)]
        field = ".".join(location) or "request"
        message = str(item.get("msg", "Invalid value"))
        errors.append({"field": field, "message": message})
    return errors


class _BodySizeLimitMiddleware:
    """Enforce the request body size for both Content-Length and chunked bodies."""

    def __init__(self, app, *, settings):
        self.app = app
        self.settings = settings

    def _limit_for(self, path: str) -> int:
        if path.endswith("/auth/login"):
            return self.settings.login_max_request_body_bytes
        if path.startswith("/api/v1/devices/") and path.endswith("/heartbeat"):
            return self.settings.heartbeat_max_request_body_bytes
        if path.startswith("/api/v1/devices/") and path.endswith("/soil-telemetry"):
            return self.settings.soil_telemetry_max_request_body_bytes
        if path.startswith("/api/v1/devices/") and path.endswith(
            "/environment-telemetry"
        ):
            return self.settings.environment_telemetry_max_request_body_bytes
        if path.startswith("/api/v1/devices/") and path.endswith("/location"):
            return self.settings.location_telemetry_max_request_body_bytes
        return self.settings.max_request_body_bytes

    async def _reject(self, scope, receive, send, status: int, code: str) -> None:
        response = JSONResponse(
            status_code=status,
            content={"error": code},
            headers={
                "X-Content-Type-Options": "nosniff",
                "X-Frame-Options": "DENY",
                "Cache-Control": "no-store",
            },
        )
        await response(scope, receive, send)

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        path = scope.get("path", "")
        limit = self._limit_for(path)
        headers = {
            key.decode("latin-1").lower(): value.decode("latin-1")
            for key, value in scope.get("headers", [])
        }
        content_length = headers.get("content-length")
        if content_length is not None:
            try:
                if int(content_length) > limit:
                    await self._reject(
                        scope, receive, send, 413, "payload_too_large"
                    )
                    return
            except ValueError:
                await self._reject(scope, receive, send, 400, "bad_request")
                return
        chunks: list[bytes] = []
        size = 0
        more_body = True
        while more_body:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body = message.get("body", b"")
            size += len(body)
            if size > limit:
                await self._reject(
                    scope, receive, send, 413, "payload_too_large"
                )
                return
            chunks.append(body)
            more_body = message.get("more_body", False)
        full_body = b"".join(chunks)
        delivered = False

        async def replay():
            nonlocal delivered
            if not delivered:
                delivered = True
                return {
                    "type": "http.request",
                    "body": full_body,
                    "more_body": False,
                }
            return await receive()

        await self.app(scope, replay, send)


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging()

    app = FastAPI(
        title="FarmTwin API",
        version="0.7.0",
        description=(
            "M01 Authentication and User Management, M02 Robot and Device "
            "Management, M03 Main Dashboard, M04 Soil Monitoring, M05 "
            "Environmental Monitoring, M06 Robot Movement and Control, and "
            "M07 GPS Tracking and Farm Mapping endpoints for FarmTwin. "
            "OpenAPI documentation is generated by FastAPI."
        ),
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=settings.trusted_host_list,
    )

    def _apply_security_headers(response, path: str, scheme: str) -> None:
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        response.headers["Permissions-Policy"] = (
            "geolocation=(), microphone=(), camera=()"
        )
        response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        if path.startswith("/api/"):
            response.headers["Content-Security-Policy"] = (
                "default-src 'none'; frame-ancestors 'none'"
            )
        else:
            response.headers["Content-Security-Policy"] = "frame-ancestors 'none'"
        if scheme == "https" or settings.environment == "production":
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains"
            )

    @app.middleware("http")
    async def security_and_size_middleware(request: Request, call_next):
        request_id = str(uuid.uuid4())
        if (
            settings.environment.lower() == "production"
            and request.url.scheme != "https"
            and not request.url.path.startswith("/docs")
            and not request.url.path.startswith("/openapi")
        ):
            response = JSONResponse(
                status_code=426,
                content={"error": "https_required"},
            )
            _apply_security_headers(response, request.url.path, "http")
            response.headers["X-Request-ID"] = request_id
            return response
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        _apply_security_headers(
            response, request.url.path, request.url.scheme
        )
        return response

    app.add_middleware(
        _BodySizeLimitMiddleware, settings=settings
    )

    @app.exception_handler(AppError)
    async def app_error_handler(_request: Request, exc: AppError):
        body: dict = {"error": exc.error}
        if exc.errors:
            body["errors"] = exc.errors
        return JSONResponse(
            status_code=exc.status_code, content=body, headers=exc.headers
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(_request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=422,
            content={"error": "validation_error", "errors": _validation_errors(exc)},
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(_request: Request, exc: StarletteHTTPException):
        code = _HTTP_ERROR_MAP.get(exc.status_code, "error")
        headers = dict(exc.headers or {})
        return JSONResponse(status_code=exc.status_code, content={"error": code}, headers=headers)

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception):
        request_id = str(uuid.uuid4())
        logger.exception("Unhandled error request_id=%s path=%s", request_id, request.url.path)
        return JSONResponse(
            status_code=500,
            content={"error": "internal_error", "request_id": request_id},
        )

    app.include_router(m01_router, prefix="/api/v1")
    app.include_router(m02_router, prefix="/api/v1")
    app.include_router(m03_router, prefix="/api/v1")
    app.include_router(m04_router, prefix="/api/v1")
    app.include_router(m05_router, prefix="/api/v1")
    app.include_router(m06_router, prefix="/api/v1")
    app.include_router(m07_router, prefix="/api/v1")
    app.include_router(m11_router, prefix="/api/v1")
    app.include_router(extended_router, prefix="/api/v1")

    @app.on_event("startup")
    def start_mqtt_transport() -> None:
        global _mqtt_service
        _mqtt_service = MQTTService(settings)
        try:
            _mqtt_service.start()
        except Exception as exc:
            logger.warning("mqtt_transport_start_failed error=%s", type(exc).__name__)
        if _mqtt_service.is_available():
            movement_transport.set_movement_transport(_mqtt_service)

    @app.on_event("shutdown")
    def stop_mqtt_transport() -> None:
        global _mqtt_service
        if _mqtt_service is not None:
            _mqtt_service.stop()
            movement_transport.set_movement_transport(
                movement_transport.NotIntegratedTransport()
            )
    return app


app = create_app()
