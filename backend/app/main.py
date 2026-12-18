from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import (
    account,
    admin,
    analytics,
    assistant,
    auth,
    dashboards,
    datasets,
    datasources,
    health,
    monitoring,
    queries,
    reports,
    security,
    sql_gen,
    workspaces,
)
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.base import Base
from app.db.session import engine
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.request_id import RequestContextMiddleware
from app.middleware.security import SecurityHeadersMiddleware
import app.models  # noqa: F401


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


def create_app() -> FastAPI:
    """Create and configure the QueryCraft FastAPI application."""
    settings = get_settings()
    configure_logging("DEBUG" if settings.debug else "INFO")

    application = FastAPI(
        title=f"{settings.app_name} API",
        version=settings.app_version,
        description="Enterprise Natural Language Data Query & Analytics Platform",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    application.add_middleware(SecurityHeadersMiddleware)
    application.add_middleware(RateLimitMiddleware)
    application.add_middleware(RequestContextMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Workspace-Id", "X-Request-Id"],
    )

    application.include_router(health.router, prefix=settings.api_v1_prefix)
    application.include_router(auth.router, prefix=settings.api_v1_prefix)
    application.include_router(account.router, prefix=settings.api_v1_prefix)
    application.include_router(workspaces.router, prefix=settings.api_v1_prefix)
    application.include_router(datasources.router, prefix=settings.api_v1_prefix)
    application.include_router(datasets.router, prefix=settings.api_v1_prefix)
    application.include_router(assistant.router, prefix=settings.api_v1_prefix)
    application.include_router(sql_gen.router, prefix=settings.api_v1_prefix)
    application.include_router(security.router, prefix=settings.api_v1_prefix)
    application.include_router(queries.router, prefix=settings.api_v1_prefix)
    application.include_router(analytics.router, prefix=settings.api_v1_prefix)
    application.include_router(dashboards.router, prefix=settings.api_v1_prefix)
    application.include_router(reports.router, prefix=settings.api_v1_prefix)
    application.include_router(admin.router, prefix=settings.api_v1_prefix)
    application.include_router(monitoring.router, prefix=settings.api_v1_prefix)
    return application


app = create_app()
