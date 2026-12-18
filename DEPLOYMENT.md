# QueryCraft Deployment Guide

## Prerequisites
- Docker & Docker Compose v2+
- Minimum 2 vCPU / 4 GB RAM for Backend, PostgreSQL, Redis, Celery Worker, and Frontend Nginx container.

## Production Deployment via Docker Compose
1. Copy `.env.example` to `.env` and set strong secrets:
   - `SECRET_KEY` (32+ random bytes)
   - `ENCRYPTION_KEY` (valid Fernet key)
   - `POSTGRES_PASSWORD`
   - Optional AI keys (`OPENAI_API_KEY`, `GEMINI_API_KEY`)
2. Build and launch all services:
   ```bash
   docker compose up -d --build
   ```
3. Run Alembic migrations:
   ```bash
   docker compose exec backend alembic upgrade head
   ```
4. Verify service health:
   - Backend Health: `http://localhost:8000/api/v1/health`
   - Prometheus Metrics: `http://localhost:8000/api/v1/monitoring/metrics`
   - Frontend UI: `http://localhost:5173`
