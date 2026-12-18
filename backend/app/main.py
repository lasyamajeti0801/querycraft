from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import health
from app.core.config import get_settings


def create_app() -> FastAPI:
    """Create and configure the QueryCraft FastAPI application."""
    settings = get_settings()
    application = FastAPI(
        title=f"{settings.app_name} API",
        version=settings.app_version,
        description="Enterprise Natural Language Data Query & Analytics Platform",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Workspace-Id", "X-Request-Id"],
    )

    application.include_router(health.router, prefix=settings.api_v1_prefix)
    return application


app = create_app()
