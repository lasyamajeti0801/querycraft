# QueryCraft — Enterprise Natural Language Data Query & Analytics Platform

QueryCraft is an enterprise AI-powered analytics platform that translates natural language questions into validated, strictly read-only SQL queries, executes them against connected enterprise databases or uploaded datasets, and generates interactive visualizations, dashboards, exports, and business insights.

## Key Capabilities
- **Authentication & RBAC (Module 1):** Registration, email verification, bcrypt password hashing, JWT access & rotated refresh tokens, TOTP MFA, session revocation, password reset, and granular RBAC (`admin`, `manager`, `analyst`, `viewer`).
- **Multi-Tenant Workspaces (Module 2):** Organizations, workspaces, departments, team invitations, and strict `X-Workspace-Id` tenant isolation.
- **Database Connectivity & Data Management (Modules 3 & 13):** Pooled read-only connectors for PostgreSQL, MySQL, SQLite, Microsoft SQL Server, plus CSV/Excel upload with automatic SQLite persistence, profiling, missing/duplicate analysis, and versioning.
- **AI Natural Language Engine & Conversational Assistant (Modules 4 & 11):** OpenAI, Gemini, and Ollama LangChain gateway (plus deterministic fallback), prompt injection guard, intent & ambiguity detection, schema linking, multi-turn context, confidence scoring, and SSE streaming.
- **Text-to-SQL Engine (Module 5):** Dialect-aware SQL generation and SQLGlot transpilation covering `SELECT`, `JOIN`, `GROUP BY`, aggregations, window functions (`DENSE_RANK`, `SUM OVER`), CTEs, subqueries, date filtering, period-over-period comparisons, self-correction, and SQL explanations.
- **Deterministic SQL Security Engine (Module 6):** AST validation via SQLGlot, DDL/DML blocking (`DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`), stacked-query prevention, JOIN/subquery/row limits, sensitive column redaction, DB-level read-only guards, query approvals, and security audit logs.
- **Query Execution Engine (Module 7):** Asynchronous execution with timeout enforcement, cancellation, pagination, Redis/fallback caching, and `EXPLAIN` execution plans.
- **Interactive Analytics & Business Insights (Modules 8 & 9):** Chart recommendations, Recharts suite (Bar, Line, Area, Pie, Scatter, Heatmap, Histogram, KPI, Pivot, Trend, Comparative), Pandas/NumPy statistics, z-score anomaly detection, linear forecasting, and separated Observed Data vs. AI Interpretations.
- **Dashboard Builder & Reporting (Modules 10 & 12):** Drag-and-drop resizable widgets, global filters, date ranges, auto-refresh, fullscreen mode, templates, CSV/JSON/Excel/PDF exports, chart SVG export, and scheduled email reports.
- **Enterprise Admin & Monitoring (Modules 14 & 15):** User/role management, AI token usage telemetry, structured JSON logging, rate limiting, security headers, health diagnostics, and Prometheus `/monitoring/metrics`.

## Quick Start (Local Development)

### Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### Docker Compose
```bash
cp .env.example .env
docker compose up --build
```

## Documentation Index
- [ARCHITECTURE.md](./ARCHITECTURE.md)
- [API_DOCUMENTATION.md](./API_DOCUMENTATION.md)
- [SECURITY.md](./SECURITY.md)
- [DEPLOYMENT.md](./DEPLOYMENT.md)
- [TESTING.md](./TESTING.md)
- [DEVELOPMENT_ROADMAP.md](./DEVELOPMENT_ROADMAP.md)
- [CONTRIBUTING.md](./CONTRIBUTING.md)
- [CHANGELOG.md](./CHANGELOG.md)
- [PROJECT_STATUS.md](./PROJECT_STATUS.md)
