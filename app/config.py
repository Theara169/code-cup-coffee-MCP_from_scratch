"""Application configuration for Code Cup Coffee MCP Server."""

import logging
import os
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "data" / "code_cup_coffee_mcp.db"


def get_database_path() -> Path:
    """Return the configured SQLite database file path."""
    raw = os.environ.get("COFFEE_DB_PATH")
    return Path(raw) if raw else DEFAULT_DB_PATH


def get_transport() -> str:
    """Return configured MCP transport ('stdio' or 'streamable-http')."""
    return os.environ.get("MCP_TRANSPORT", "stdio").strip().lower()


def get_http_settings() -> tuple[str, int, bool]:
    """Return (host, port, stateless_http) for Streamable HTTP mode."""
    host = os.environ.get("MCP_HOST", "0.0.0.0")
    port = int(os.environ.get("MCP_PORT", "8000"))
    stateless = os.environ.get("MCP_STATELESS_HTTP", "false").strip().lower() == "true"
    return host, port, stateless


def configure_logging() -> logging.Logger:
    """Configure structured logging to stderr (never stdout, to protect STDIO)."""
    level_name = os.environ.get("LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)

    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        stream=sys.stderr,
        force=True,
    )
    return logging.getLogger("code_cup_coffee_mcp")
