# QueryCraft System Architecture

## High-Level Architecture

```
React + TypeScript + Tailwind SPA (frontend/)
        │  REST JSON / SSE (/api/v1/*)
        ▼
FastAPI Gateway + Middleware (backend/app/main.py)
  ├── SecurityHeadersMiddleware + RateLimitMiddleware + RequestContextMiddleware
  ├── Auth / RBAC / TenantContext (X-Workspace-Id isolation)
  ├── AI Gateway (OpenAI / Gemini / Ollama / Deterministic Fallback)
  ├── Text-to-SQL & SQLGlot Transpiler
  ├── Deterministic SQL Security Engine (AST + Injection + Complexity + Column Policy)
  ├── Async Query Executor ──▶ Redis Cache & Celery Workers
  ├── Analytics & Insights (Pandas / NumPy / Anomaly / Forecasting)
  └── Reporting & Exports (CSV / JSON / OpenPyXL / ReportLab PDF)
        │
        ├── Metadata DB: PostgreSQL (or SQLite in local dev/tests)
        └── Target Data Sources: PostgreSQL, MySQL, SQLite, MSSQL, CSV/Excel Stores
```

## Multi-Tenant Isolation Model
Every tenant-owned entity (`DataSource`, `Dataset`, `Conversation`, `QueryExecution`, `Dashboard`, `ScheduledReport`, `SecurityAuditLog`) carries a `workspace_id` column via `TenantMixin`. All endpoints depend on `get_tenant_context()`, which verifies active `WorkspaceMembership` for the authenticated user before executing any database lookup.
