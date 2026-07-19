import json
import time
from typing import Any, Optional

import redis.asyncio as aioredis

from app.core.config import settings

_redis: Optional[aioredis.Redis] = None


def _redis_url() -> str:
    return getattr(settings, "REDIS_URL", None) or "redis://redis:6379/0"


async def get_redis() -> aioredis.Redis:
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(
            _redis_url(),
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
            retry_on_timeout=True,
        )
    return _redis


async def close_redis() -> None:
    global _redis
    if _redis is not None:
        await _redis.close()
        _redis = None


async def cache_get(key: str) -> Optional[str]:
    try:
        r = await get_redis()
        return await r.get(key)
    except Exception:
        return None


async def cache_set(key: str, value: str, ttl: int = 300) -> None:
    try:
        r = await get_redis()
        await r.setex(key, ttl, value)
    except Exception:
        pass


async def cache_delete(key: str) -> None:
    try:
        r = await get_redis()
        await r.delete(key)
    except Exception:
        pass


async def cache_get_json(key: str) -> Optional[Any]:
    raw = await cache_get(key)
    if raw is None:
        return None
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return None


async def cache_set_json(key: str, value: Any, ttl: int = 300) -> None:
    await cache_set(key, json.dumps(value, default=str), ttl)


BID_RATE_PREFIX = "bid_rate:"
LOGIN_ATTEMPT_PREFIX = "login_attempt:"
BAN_PREFIX = "ban:"
BAN_LEVEL_PREFIX = "ban_level:"
BAN_DURATIONS = [60, 300, 900, 3600]


async def check_bid_rate(user_id: int, limit: int = 10, window: int = 60) -> tuple[bool, Optional[int]]:
    key = f"{BID_RATE_PREFIX}{user_id}"
    now = int(time.time())
    window_start = now - window
    try:
        r = await get_redis()
        async with r.pipeline(transaction=True) as pipe:
            await pipe.zremrangebyscore(key, 0, window_start)
            await pipe.zcard(key)
            await pipe.zadd(key, {str(now): now})
            await pipe.expire(key, window)
            results = await pipe.execute()
        count = int(results[1])
        if count >= limit:
            oldest = await r.zrange(key, 0, 0, withscores=True)
            retry_after = window - (now - int(oldest[0][1])) if oldest else window
            return False, retry_after
        return True, None
    except Exception:
        return True, None


async def record_login_attempt(ip: str) -> tuple[bool, Optional[int]]:
    key = f"{LOGIN_ATTEMPT_PREFIX}{ip}"
    ban_key = f"{BAN_PREFIX}{ip}"
    ban_level_key = f"{BAN_LEVEL_PREFIX}{ip}"
    now = int(time.time())
    MAX_ATTEMPTS = 5
    WINDOW = 300
    try:
        r = await get_redis()
        ban_ttl = await r.ttl(ban_key)
        if ban_ttl > 0:
            return False, int(ban_ttl)

        async with r.pipeline(transaction=True) as pipe:
            await pipe.zremrangebyscore(key, 0, now - WINDOW)
            await pipe.zadd(key, {str(now): now})
            await pipe.zcard(key)
            await pipe.expire(key, WINDOW)
            results = await pipe.execute()
        count = int(results[2])

        if count >= MAX_ATTEMPTS:
            ban_level = int(await r.get(ban_level_key) or "0")
            duration = BAN_DURATIONS[min(ban_level, len(BAN_DURATIONS) - 1)]
            await r.setex(ban_key, duration, "1")
            await r.incr(ban_level_key)
            await r.expire(ban_level_key, 3600)
            return False, duration
        return True, None
    except Exception:
        return True, None


async def clear_login_attempts(ip: str) -> None:
    try:
        r = await get_redis()
        await r.delete(f"{LOGIN_ATTEMPT_PREFIX}{ip}", f"{BAN_PREFIX}{ip}", f"{BAN_LEVEL_PREFIX}{ip}")
    except Exception:
        pass
