"""Security foundation: rate limiting, security headers, CORS helpers."""
from __future__ import annotations

from fastapi import Request, Response
from slowapi import Limiter
from slowapi.util import get_remote_address

# ── Rate limiter ──────────────────────────────────────────────────────────────
# Uses in-process memory store (per-process, resets on restart).
# For multi-worker deployments, swap the storage_uri to Redis.
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["200/minute"],
    storage_uri="memory://",
)

# ── Security response headers ─────────────────────────────────────────────────
_SECURITY_HEADERS: dict[str, str] = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "SAMEORIGIN",
    "X-XSS-Protection": "1; mode=block",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Cache-Control": "no-store",
}


async def security_headers_middleware(request: Request, call_next) -> Response:
    """Middleware that appends security headers to every response."""
    response: Response = await call_next(request)
    # Only apply to API / HTML responses, not binary assets
    for key, value in _SECURITY_HEADERS.items():
        response.headers.setdefault(key, value)
    return response
