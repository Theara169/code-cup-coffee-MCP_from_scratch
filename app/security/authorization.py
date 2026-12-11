"""Authentication, RBAC authorization, and HTTP origin validation.

MCP itself is a transport/protocol layer—it does not enforce application
permissions automatically. This module implements:
1. Authentication (verifying caller identity via token or STDIO role context)
2. Authorization (Role-Based Access Control per tool)
3. Human-in-the-loop approval guard for destructive operations
4. HTTP Origin validation (anti-DNS-rebinding / anti-CSRF)
"""

from contextvars import ContextVar
from enum import StrEnum
import hmac
import os

from mcp.server.mcpserver.exceptions import ToolError


class Role(StrEnum):
    """Application roles for Code Cup Coffee."""

    GUEST = "guest"
    CUSTOMER = "customer"
    BARISTA = "barista"
    MANAGER = "manager"


class AuthorizationError(PermissionError):
    """Raised when an authenticated caller lacks permission for an action."""


# Async-safe per-request role override (used by Streamable HTTP middleware)
request_role_var: ContextVar[Role | None] = ContextVar("request_role", default=None)


# Tool-level RBAC policy matrix
TOOL_PERMISSIONS: dict[str, set[Role]] = {
    "ping": {Role.GUEST, Role.CUSTOMER, Role.BARISTA, Role.MANAGER},
    "get_coffee_menu": {Role.GUEST, Role.CUSTOMER, Role.BARISTA, Role.MANAGER},
    "search_coffee_products": {Role.GUEST, Role.CUSTOMER, Role.BARISTA, Role.MANAGER},
    "get_product_details": {Role.GUEST, Role.CUSTOMER, Role.BARISTA, Role.MANAGER},
    "calculate_order_total": {Role.GUEST, Role.CUSTOMER, Role.BARISTA, Role.MANAGER},
    "check_order_status": {Role.CUSTOMER, Role.BARISTA, Role.MANAGER},
    "get_inventory_status": {Role.BARISTA, Role.MANAGER},
    "get_sales_report": {Role.MANAGER},
    "get_top_selling_products": {Role.MANAGER},
    "cancel_order": {Role.MANAGER},
}


def authenticate_token(token: str | None) -> Role:
    """Authenticate a Bearer token against environment-configured keys.

    Uses constant-time `hmac.compare_digest` to avoid timing side-channels.
    """
    if not token or not token.strip():
        raise AuthorizationError("Missing authentication token.")

    candidate = token.strip()
    role_env_map = [
        (Role.MANAGER, os.environ.get("COFFEE_MANAGER_KEY", "")),
        (Role.BARISTA, os.environ.get("COFFEE_BARISTA_KEY", "")),
        (Role.CUSTOMER, os.environ.get("COFFEE_CUSTOMER_KEY", "")),
    ]
    for role, expected in role_env_map:
        if expected and hmac.compare_digest(candidate, expected):
            return role

    raise AuthorizationError("Invalid authentication token.")


def get_current_role() -> Role:
    """Resolve the active caller role for the current execution context.

    Checks async request ContextVar (HTTP), then `COFFEE_API_KEY`, then
    `COFFEE_ROLE` (defaulting to `manager` for local STDIO development).
    """
    ctx_role = request_role_var.get()
    if ctx_role is not None:
        return ctx_role

    api_key = os.environ.get("COFFEE_API_KEY")
    if api_key is not None and api_key.strip():
        return authenticate_token(api_key)

    raw_role = os.environ.get("COFFEE_ROLE", Role.MANAGER.value).strip().lower()
    try:
        return Role(raw_role)
    except ValueError as exc:
        raise AuthorizationError(f"Unknown role '{raw_role}'.") from exc


def authorize_tool(tool_name: str, role: Role | None = None) -> Role:
    """Verify that the caller's role is permitted to invoke `tool_name`.

    Raises `ToolError` when authorization fails so MCP clients receive a
    clean protocol error without leaking internal policy details.
    """
    try:
        active_role = role or get_current_role()
    except AuthorizationError as exc:
        raise ToolError(f"Authentication failed: {exc}") from exc

    allowed = TOOL_PERMISSIONS.get(tool_name)
    if allowed is None:
        raise ToolError(f"Access denied: tool '{tool_name}' has no permission policy.")

    if active_role not in allowed:
        raise ToolError(
            f"Permission denied: role '{active_role.value}' cannot invoke '{tool_name}'."
        )
    return active_role


def require_human_approval(action_name: str, approved: bool) -> None:
    """Enforce explicit human confirmation before executing destructive actions."""
    if not approved:
        raise ToolError(
            f"Human approval required: '{action_name}' is a destructive action. "
            f"Ask the user for explicit confirmation and retry with human_approved=true."
        )


def validate_origin(origin: str | None, allowed_origins: list[str] | None = None) -> bool:
    """Validate HTTP Origin header to prevent DNS rebinding and CSRF attacks."""
    if not origin:
        return True  # Non-browser clients (CLI/STDIO/curl) typically omit Origin

    defaults = ["http://localhost", "http://127.0.0.1"]
    configured = os.environ.get("ALLOWED_ORIGINS", "")
    allowlist = (
        allowed_origins
        if allowed_origins is not None
        else ([o.strip() for o in configured.split(",") if o.strip()] or defaults)
    )
    return any(origin.startswith(prefix) for prefix in allowlist)


def validate_bearer_header(auth_header: str | None) -> Role:
    """Extract and validate an HTTP `Authorization: Bearer <token>` header."""
    if not auth_header or not auth_header.startswith("Bearer "):
        raise AuthorizationError("Missing or malformed Bearer Authorization header.")
    token = auth_header.removeprefix("Bearer ").strip()
    return authenticate_token(token)
