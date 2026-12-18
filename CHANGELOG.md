# Changelog

## [1.0.0] - 2026-12-18

### Added
- **Architecture & Infrastructure:** FastAPI application factory, SQLAlchemy 2.0 + Alembic migrations, structured JSON logging, request correlation IDs, security headers, rate limiting, Redis client with local fallback, Celery worker configuration, and React + TypeScript + Tailwind SPA shell.
- **Module 1 (Authentication & Authorization):** Registration, email verification, bcrypt password hashing, JWT + rotated refresh tokens, session revocation, password reset, TOTP MFA, and RBAC.
- **Module 2 (Enterprise Workspaces):** Organizations, multi-tenant workspaces, departments, team invitations, and `X-Workspace-Id` tenant isolation.
- **Modules 3 & 13 (Database Connectivity & Data Management):** Pooled read-only connectors for PostgreSQL, MySQL, SQLite, and MSSQL; Fernet credential encryption; schema discovery; CSV/Excel upload with profiling and versioning.
- **Modules 4 & 11 (AI NLP & Conversational Assistant):** Multi-provider AI gateway (OpenAI, Gemini, Ollama, deterministic fallback), prompt injection protection, intent/ambiguity detection, schema linking, multi-turn context, SSE streaming, and suggested questions.
- **Module 5 (Text-to-SQL Engine):** SQLGlot transpilation and generation supporting `SELECT`, `JOIN`, `GROUP BY`, aggregations, CTEs, window functions, subqueries, date filtering, period comparisons, self-correction, and SQL explanations.
- **Module 6 (SQL Security Engine):** Deterministic AST validation, DDL/DML & SQLi blocking, complexity/row limits, sensitive column masking, DB-level read-only guards, query approval workflow, and security audit logs.
- **Module 7 (Query Execution):** Async execution with timeout, cancellation, pagination, Redis result caching, and `EXPLAIN` plans.
- **Modules 8 & 9 (Interactive Analytics & AI Insights):** Chart recommendations, Recharts visualization suite (11 chart/table types), Pandas/NumPy statistics, anomaly detection, forecasting, and Observed vs. AI-Interpreted insights.
- **Modules 10 & 12 (Dashboard Builder & Reporting):** Drag-and-drop resizable dashboards, filters, auto-refresh, fullscreen mode, templates, CSV/JSON/Excel/PDF exports, chart SVG export, and scheduled reports.
- **Modules 14 & 15 (Enterprise Admin & Monitoring):** User/role/org management, AI token telemetry, system settings, health diagnostics, Prometheus `/monitoring/metrics`, Docker Compose stack, and GitHub Actions CI/Security workflows.
