from __future__ import annotations

from typing import Any

from .config import Settings


def build_auth(settings: Settings) -> Any | None:
    """Return a FastMCP auth provider, or None when auth is disabled."""
    if not settings.auth_enabled:
        return None

    raise RuntimeError(
        "MCP_AUTH_ENABLED is true but build_auth() is not implemented. "
        "Implement it (see https://gofastmcp.com/servers/auth) or set "
        "MCP_AUTH_ENABLED=false for local development."
    )
