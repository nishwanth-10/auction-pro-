import time
from collections import defaultdict
from collections.abc import Awaitable, Callable
from typing import Optional

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from app.core.redis import clear_login_attempts as redis_clear_attempts
from app.core.redis import record_login_attempt as redis_record_attempt

AUTH_PATHS = {
    "/api/v1/auth/login",
    "/api/v1/auth/register",
    "/api/v1/auth/forgot-password",
    "/api/v1/auth/reset-password",
    "/api/v1/auth/send-verification",
}

MAX_ATTEMPTS = 5
WINDOW_SECONDS = 300
BAN_DURATIONS = [60, 300, 900, 3600]


class InMemoryRateStore:
    def __init__(self):
        self._attempts: dict[str, list[float]] = defaultdict(list)
        self._bans: dict[str, float] = {}

    def record_attempt(self, key: str) -> None:
        now = time.time()
        self._attempts[key] = [t for t in self._attempts[key] if now - t < WINDOW_SECONDS]
        self._attempts[key].append(now)

    def attempt_count(self, key: str) -> int:
        now = time.time()
        self._attempts[key] = [t for t in self._attempts[key] if now - t < WINDOW_SECONDS]
        return len(self._attempts[key])

    def is_banned(self, key: str) -> Optional[float]:
        now = time.time()
        if key in self._bans:
            until = self._bans[key]
            if now < until:
                return until - now
            del self._bans[key]
        return None

    def ban(self, key: str, ban_level: int) -> None:
        duration = BAN_DURATIONS[min(ban_level, len(BAN_DURATIONS) - 1)]
        self._bans[key] = time.time() + duration

    def clear_key(self, key: str) -> None:
        self._attempts.pop(key, None)
        self._bans.pop(key, None)


store = InMemoryRateStore()


def _build_key(request: Request) -> str:
    client_ip = request.client.host if request.client else "unknown"
    return f"{client_ip}"


async def _record_attempt(ip: str) -> None:
    try:
        await redis_record_attempt(ip)
    except Exception:
        store.record_attempt(ip)


async def _clear_attempts(ip: str) -> None:
    try:
        await redis_clear_attempts(ip)
    except Exception:
        store.clear_key(ip)


async def _is_banned(ip: str) -> Optional[float]:
    try:
        from app.core.redis import get_redis
        r = await get_redis()
        ban_ttl = await r.ttl(f"ban:{ip}")
        if ban_ttl > 0:
            return int(ban_ttl)
        return None
    except Exception:
        return store.is_banned(ip)


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        path = request.url.path
        if path not in AUTH_PATHS:
            return await call_next(request)

        key = _build_key(request)
        ban_remaining = await _is_banned(key)
        if ban_remaining is not None:
            return JSONResponse(
                status_code=429,
                content={"detail": f"Too many requests. Try again in {int(ban_remaining)} seconds."},
                headers={"Retry-After": str(int(ban_remaining))},
            )

        response = await call_next(request)

        if response.status_code >= 400:
            await _record_attempt(key)

        if response.status_code < 400:
            await _clear_attempts(key)

        return response


def register_rate_limit_middleware(app: FastAPI) -> None:
    app.add_middleware(RateLimitMiddleware)
