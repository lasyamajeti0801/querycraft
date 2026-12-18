import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.logging import request_id_ctx, tenant_id_ctx


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Propagate or generate X-Request-Id and bind correlation contextvars."""

    async def dispatch(self, request: Request, call_next) -> Response:
        req_id = request.headers.get("X-Request-Id") or str(uuid.uuid4())
        tenant_id = request.headers.get("X-Workspace-Id", "-")
        tok_req = request_id_ctx.set(req_id)
        tok_ten = tenant_id_ctx.set(tenant_id)
        try:
            response = await call_next(request)
            response.headers["X-Request-Id"] = req_id
            return response
        finally:
            request_id_ctx.reset(tok_req)
            tenant_id_ctx.reset(tok_ten)
