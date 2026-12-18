import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.config import get_settings
from app.core.redis import get_redis_client


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Fixed-window API rate limiting middleware backed by Redis or local cache."""

    async def dispatch(self, request: Request, call_next) -> Response:
        if request.url.path.endswith("/health") or request.url.path.endswith("/health/live"):
            return await call_next(request)

        settings = get_settings()
        limit = settings.rate_limit_requests_per_minute
        client_ip = request.client.host if request.client else "unknown"
        window = int(time.time() // 60)
        key = f"ratelimit:{client_ip}:{window}"

        cache = get_redis_client()
        count = cache.incr(key)
        if count == 1:
            cache.expire(key, 60)

        if count > limit:
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Please retry shortly."},
                headers={"Retry-After": "60", "X-RateLimit-Limit": str(limit)},
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(max(0, limit - count))
        return response
