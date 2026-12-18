# QueryCraft Development Roadmap

## Vision
Build **QueryCraft**, an enterprise-grade Natural Language Data Query & Analytics Platform enabling teams to explore databases securely without writing SQL manually.

## Milestone & PR Allocation Plan

| Phase | Default-Branch Commits | Planned PRs | Scope |
|---|---:|---:|---|
| 1. Repository initialization | 4 | 5 | Git setup, backend/frontend manifests, roadmap, contributing guide |
| 2. Application architecture | 6 | 8 | FastAPI core, SQLAlchemy/Alembic, Redis/Celery, logging, UI shell & theme |
| 3. Authentication | 8 | 12 | Registration, JWT/refresh tokens, RBAC, MFA (TOTP), password reset, sessions |
| 4. Workspace management | 6 | 9 | Organizations, workspaces, departments, invitations, multi-tenant isolation |
| 5. Database connectivity | 8 | 12 | PostgreSQL, MySQL, SQLite, MSSQL, CSV/Excel ingestion, schema discovery, profiling |
| 6. Natural language processing | 10 | 15 | OpenAI/Gemini/Ollama gateway, prompt guard, intent classification, conversational assistant |
| 7. Text-to-SQL engine | 10 | 15 | SQLGlot dialects, JOIN/CTE/window/ranking generation, self-correction, SQL explainer |
| 8. SQL security | 8 | 12 | AST read-only validation, SQLi/DDL blocking, complexity limits, column masking, approvals |
| 9. Query execution | 6 | 9 | Async execution, cancellation, pagination, Redis cache, EXPLAIN plans |
| 10. Analytics and visualization | 8 | 12 | Chart recommender, Recharts/Plotly suite, Pandas/NumPy stats, anomaly & AI insights |
| 11. Dashboard builder | 6 | 10 | Drag-and-drop grid, resize, global filters, auto-refresh, sharing, templates |
| 12. Reporting and exports | 5 | 8 | CSV/JSON/Excel/PDF exports, scheduled reports, email delivery, permissions |
| 13. Enterprise administration | 5 | 8 | User/org/role admin, AI token telemetry, rate limits, Prometheus metrics, audit logs |
| 14. Testing and optimization | 6 | 10 | Pytest API/security/perf suites, Vitest, Playwright E2E, accessibility, optimization |
| 15. Documentation and deployment | 4 | 5 | Dockerfiles, Docker Compose, GitHub Actions CI/Security, full documentation suite |
| **Total** | **100** | **150** | **Full production-ready platform** |
