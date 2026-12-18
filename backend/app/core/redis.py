import fnmatch
import time
from typing import Any, Optional

import redis

from app.core.config import get_settings


class InMemoryCacheBackend:
    """Thread-safe-enough local fallback cache when Redis is unavailable."""

    def __init__(self) -> None:
        self._store: dict[str, tuple[str, Optional[float]]] = {}

    def get(self, key: str) -> Optional[str]:
        item = self._store.get(key)
        if not item:
            return None
        val, expires_at = item
        if expires_at is not None and time.time() > expires_at:
            self._store.pop(key, None)
            return None
        return val

    def set(self, key: str, value: str, ex: Optional[int] = None) -> bool:
        expires_at = time.time() + ex if ex else None
        self._store[key] = (value, expires_at)
        return True

    def delete(self, *keys: str) -> int:
        removed = 0
        for key in keys:
            if key in self._store:
                del self._store[key]
                removed += 1
        return removed

    def incr(self, key: str) -> int:
        current = int(self.get(key) or 0) + 1
        existing = self._store.get(key)
        exp = existing[1] if existing else None
        self._store[key] = (str(current), exp)
        return current

    def expire(self, key: str, seconds: int) -> bool:
        item = self._store.get(key)
        if not item:
            return False
        self._store[key] = (item[0], time.time() + seconds)
        return True

    def keys(self, pattern: str = "*") -> list[str]:
        return [k for k in list(self._store.keys()) if fnmatch.fnmatch(k, pattern)]

    def ping(self) -> bool:
        return True


_fallback_cache = InMemoryCacheBackend()
_redis_client: Optional[Any] = None


def get_redis_client() -> Any:
    """Return a Redis client, falling back to an in-memory cache if unreachable."""
    global _redis_client
    if _redis_client is not None:
        return _redis_client

    settings = get_settings()
    try:
        client = redis.Redis.from_url(settings.redis_url, decode_responses=True, socket_timeout=1)
        client.ping()
        _redis_client = client
    except Exception:
        _redis_client = _fallback_cache
    return _redis_client


def reset_cache_client() -> None:
    """Reset cached Redis client (used in tests)."""
    global _redis_client
    _redis_client = None
    _fallback_cache._store.clear()
