"""Query cancellation and Redis cache consistency integration tests (pending Redis container)."""
from app.services.query_cache import get_cached_query_result, set_cached_query_result


def test_query_cache_roundtrip():
    set_cached_query_result("ws-1", "ds-1", "SELECT 1", {"columns": ["a"], "rows": [{"a": 1}]})
    cached = get_cached_query_result("ws-1", "ds-1", "SELECT 1")
    assert cached is not None
    assert cached["rows"][0]["a"] == 1
