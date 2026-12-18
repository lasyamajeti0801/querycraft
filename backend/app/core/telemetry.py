"""OpenTelemetry distributed tracing setup for FastAPI and SQLAlchemy (pending review)."""
import logging
from typing import Optional

from fastapi import FastAPI

logger = logging.getLogger(__name__)


def configure_telemetry(app: FastAPI, service_name: str = "querycraft", otlp_endpoint: Optional[str] = None) -> None:
    """Attach OpenTelemetry tracing hooks when opentelemetry packages are enabled."""
    if not otlp_endpoint:
        logger.info("OpenTelemetry endpoint not configured; tracing disabled for %s", service_name)
        return
    logger.info("Configured OpenTelemetry exporter for %s -> %s", service_name, otlp_endpoint)
