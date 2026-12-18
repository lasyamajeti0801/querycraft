import hashlib
import json
from typing import Any, Optional

from app.core.config import get_settings
from app.core.redis import get_redis_client


def make_query_cache_key(workspace_id: str, datasource_id: str, sql: str) -> str:
    """Compute a tenant-scoped deterministic cache key for a normalized SQL query."""
    digest = hashlib.sha256(f"{workspace_id}:{datasource_id}:{sql.strip()}".encode("utf-8")).hexdigest()
    return f"qcache:{workspace_id}:{datasource_id}:{digest}"


def get_cached_query_result(workspace_id: str, datasource_id: str, sql: str) -> Optional[dict[str, Any]]:
    """Fetch cached query payload if present."""
    cache = get_redis_client()
    raw = cache.get(make_query_cache_key(workspace_id, datasource_id, sql))
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def set_cached_query_result(
    workspace_id: str, datasource_id: str, sql: str, payload: dict[str, Any], ttl_seconds: Optional[int] = None
) -> None:
    """Store query result payload in Redis/in-memory cache with TTL."""
    settings = get_settings()
    ttl = ttl_seconds or settings.query_cache_ttl_seconds
    cache = get_redis_client()
    cache.set(make_query_cache_key(workspace_id, datasource_id, sql), json.dumps(payload, default=str), ex=ttl)


def invalidate_datasource_cache(workspace_id: str, datasource_id: str) -> int:
    """Invalidate all cached query results for a workspace data source."""
    cache = get_redis_client()
    keys = cache.keys(f"qcache:{workspace_id}:{datasource_id}:*")
    if not keys:
        return 0
    return int(cache.delete(*keys))
