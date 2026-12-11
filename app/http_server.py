"""Production Streamable HTTP ASGI application for Code Cup Coffee MCP Server.

Adds:
- `/health` readiness/liveness probe verifying database connectivity
- HTTP Origin validation (anti-DNS-rebinding / anti-CSRF)
- Optional Bearer token authentication (`REQUIRE_HTTP_AUTH=true`)
- Async-safe per-request role propagation via ContextVar
"""

import os

from starlette.applications import Starlette
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

from mcp.server import MCPServer

from app.database.connection import DatabaseError, get_connection
from app.database.queries import database_has_tables
from app.security.authorization import (
    AuthorizationError,
    request_role_var,
    validate_bearer_header,
    validate_origin,
)


async def health_check(_request: Request) -> JSONResponse:
    """Liveness and readiness check verifying SQLite database availability."""
    try:
        with get_connection() as conn:
            ready = database_has_tables(conn)
        status_code = 200 if ready else 503
        return JSONResponse(
            {
                "status": "ok" if ready else "degraded",
                "service": "code-cup-coffee-mcp",
                "database_ready": ready,
            },
            status_code=status_code,
        )
    except DatabaseError as exc:
        return JSONResponse(
            {"status": "error", "detail": str(exc)},
            status_code=503,
        )


class SecurityMiddleware(BaseHTTPMiddleware):
    """Enforces Origin validation and optional Bearer auth on HTTP requests."""

    async def dispatch(self, request: Request, call_next) -> Response:  # type: ignore[override]
        origin = request.headers.get("origin")
        if not validate_origin(origin):
            return JSONResponse(
                {"error": "Forbidden: untrusted Origin header."},
                status_code=403,
            )

        require_auth = (
            os.environ.get("REQUIRE_HTTP_AUTH", "false").strip().lower() == "true"
        )
        token_ctx = None
        if require_auth and request.url.path != "/health":
            try:
                role = validate_bearer_header(request.headers.get("authorization"))
                token_ctx = request_role_var.set(role)
            except AuthorizationError as exc:
                return JSONResponse(
                    {"error": f"Unauthorized: {exc}"},
                    status_code=401,
                )

        try:
            return await call_next(request)
        finally:
            if token_ctx is not None:
                request_role_var.reset(token_ctx)


def create_http_app(
    mcp: MCPServer,
    *,
    host: str = "0.0.0.0",
    stateless_http: bool = False,
) -> Starlette:
    """Build the production Starlette ASGI app wrapping MCP Streamable HTTP."""
    app = mcp.streamable_http_app(
        streamable_http_path="/mcp",
        stateless_http=stateless_http,
        host=host,
    )
    app.router.routes.insert(0, Route("/health", health_check, methods=["GET"]))
    app.add_middleware(SecurityMiddleware)
    return app
