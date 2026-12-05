"""Master-token resolution and loopback-first access control.

The token authenticates the local unified master/gateway. It is deliberately
**never committed**: public repositories cannot keep shared secrets, and the
previous hard-coded value must be treated as compromised.

Resolution order:

1. ``LOOM_MASTER_TOKEN`` environment variable
2. ``$LOOM_HOME/master_token`` (``~/.loom/master_token`` by default)
3. ``.loom_master_token`` at the repository root (gitignored)

Callers fail closed: ``get_master_token`` returns an empty string when nothing is
configured. ``ensure_token`` generates one on first use so a non-loopback bind
never serves unauthenticated requests.
"""
from __future__ import annotations

import hmac
import os
import secrets
from pathlib import Path

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

REPO_ROOT = Path(__file__).resolve().parents[1]

TOKEN_ENV = "LOOM_MASTER_TOKEN"
EXEMPT_PATHS = frozenset({"/health", "/api/health"})
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "::1", "localhost"})
_LOCAL_PORTS = (8087, 8002, 8090, 3000)


def loom_home() -> Path:
    """Returns the per-user Loom state directory (``LOOM_HOME`` or ``~/.loom``)."""
    return Path(os.environ.get("LOOM_HOME") or (Path.home() / ".loom"))


def token_path() -> Path:
    return loom_home() / "master_token"


def get_master_token() -> str:
    """Return the configured fabric token, or an empty string."""
    env_value = os.environ.get(TOKEN_ENV, "").strip()
    if env_value:
        return env_value
    for candidate in (token_path(), REPO_ROOT / ".loom_master_token"):
        try:
            if candidate.is_file():
                value = candidate.read_text(encoding="utf-8").strip()
                if value:
                    return value
        except OSError:
            continue
    return ""


def load_token() -> str:
    """Alias for :func:`get_master_token`."""
    return get_master_token()


def ensure_token() -> str:
    """Returns the token, generating and storing one on first call."""
    token = get_master_token()
    if token:
        return token
    token = secrets.token_urlsafe(32)
    path = token_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(token + "\n", encoding="utf-8")
    try:
        path.chmod(0o600)
    except OSError:
        pass
    return token


def trust_loopback() -> bool:
    raw = (os.environ.get("LOOM_TRUST_LOOPBACK", "1") or "1").strip().lower()
    return raw not in {"0", "false", "no", "off"}


def is_loopback_host(host: str) -> bool:
    host = (host or "").strip("[]")
    return host in LOOPBACK_HOSTS or host.startswith("127.")


def cors_origins() -> list[str]:
    """Origins allowed to call the APIs with credentials (never ``*``)."""
    origins = [
        f"{scheme}://{host}:{port}"
        for scheme in ("http", "https")
        for host in ("127.0.0.1", "localhost")
        for port in _LOCAL_PORTS
    ]
    extra = os.environ.get("LOOM_CORS_ORIGINS", "")
    origins.extend(item.strip() for item in extra.split(",") if item.strip())
    return origins


def _presented_token(request: Request) -> str:
    header = request.headers.get("authorization", "")
    if header.lower().startswith("bearer "):
        return header[7:].strip()
    return (
        request.headers.get("x-fabric-token", "").strip()
        or request.headers.get("x-loom-token", "").strip()
    )


def _client_is_loopback(request: Request) -> bool:
    client = request.client
    return bool(client) and is_loopback_host(client.host)


def require_loopback_or_token(request: Request) -> None:
    """Requires loopback trust or a valid fabric token; fails closed when unconfigured."""
    if trust_loopback() and _client_is_loopback(request):
        return
    from fastapi import HTTPException

    expected = get_master_token()
    presented = _presented_token(request)
    if not expected or not presented or not hmac.compare_digest(presented, expected):
        raise HTTPException(status_code=401, detail="missing or invalid X-Fabric-Token")


class TokenGuardMiddleware(BaseHTTPMiddleware):
    """Requires the Loom token for every non-loopback client."""

    async def dispatch(self, request: Request, call_next):
        if request.method == "OPTIONS" or request.url.path in EXEMPT_PATHS:
            return await call_next(request)
        if trust_loopback() and _client_is_loopback(request):
            return await call_next(request)
        expected = ensure_token()
        presented = _presented_token(request)
        if presented and hmac.compare_digest(presented, expected):
            return await call_next(request)
        return JSONResponse({"detail": "missing or invalid Loom token"}, status_code=401)


def code_execution_enabled() -> bool:
    """Arbitrary Python execution is opt-in because it is not a sandbox."""
    return (os.environ.get("LOOM_ENABLE_CODE_EXEC", "0") or "0").strip().lower() in {
        "1", "true", "yes", "on"
    }


def require_code_execution() -> None:
    if not code_execution_enabled():
        raise PermissionError(
            "Python code execution is disabled. Set LOOM_ENABLE_CODE_EXEC=1 only in a "
            "disposable environment you trust; the in-process interpreter is not a security sandbox."
        )


def exposure_notice(host: str) -> str:
    """One-line hint to print when binding to a non-loopback address."""
    if is_loopback_host(host):
        return ""
    ensure_token()
    return (
        f"Binding {host}: remote clients must send the token from {token_path()} "
        f"as 'Authorization: Bearer <token>' or 'X-Fabric-Token'."
    )
