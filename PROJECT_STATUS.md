# QueryCraft Project Status

- **Repository:** https://github.com/lasyamajeti0801/querycraft
- **Default Branch (`main`):** 100 commits across 15 planned engineering phases
- **Pull Requests:** 150 total (99 merged into `main`, 51 open enhancement/review PRs, 0 closed unmerged)

## Implemented Core Modules (15 / 15)
1. Authentication and Authorization (JWT, Refresh Rotation, RBAC, TOTP MFA, Email Verify, Password Reset, Sessions)
2. Enterprise Workspace & Multi-Tenant Isolation
3. Database Connectivity (PostgreSQL, MySQL, SQLite, MSSQL, CSV, Excel)
4. AI Natural Language Engine (OpenAI, Gemini, Ollama, Fallback, Prompt Guard, Intent, Schema Linker)
5. Text-to-SQL Engine (SQLGlot dialects, JOIN, GROUP BY, CTE, Window, Subquery, Comparative, Self-Correction)
6. SQL Security Engine (AST Read-Only, DDL/DML Blocking, Complexity Caps, Column Redaction, Approvals, Audit Logs)
7. Query Execution Engine (Async Runner, Cancellation, Pagination, Cache, EXPLAIN Plans)
8. Interactive Analytics (Chart Recommender + Bar, Line, Area, Pie, Scatter, Heatmap, Histogram, KPI, Pivot, Trend, Comparative)
9. AI Business Insights (Observed Data vs. AI Interpretations, Anomaly Detection, Statistical Summaries, Forecasting)
10. Dashboard Builder (Drag-and-Drop, Resize, Filters, Date Range, Auto-Refresh, Fullscreen, Sharing, Templates)
11. Conversational Data Assistant (Multi-turn History, SSE Streaming, Suggestions, Bookmarks)
12. Reporting and Exports (CSV, JSON, Excel, PDF, Chart SVG Export, Scheduled Email Reports, History, RBAC)
13. Data Management (CSV/Excel Upload, Profiling, Missing/Duplicate Analysis, Versioning, Deletion)
14. Enterprise Administration (Users, Orgs, Roles, Data Sources, AI Token Usage, Settings, Audit Logs)
15. Monitoring and Security (Structured JSON Logging, Rate Limiting, CORS, Security Headers, Health & Prometheus Metrics)

## Notes & Pending Items
- **GitHub Actions Activation:** Workflow definitions are provided under `ci/github-actions/` (`ci.yml`, `security.yml`) along with `Makefile`. Pushing directly to `.github/workflows/` requires a GitHub token with the `workflow` OAuth scope (`gh auth refresh -s workflow`).
- **Pending Open PR Enhancements (51 Open PRs):** Optional connectors (Snowflake, BigQuery, DuckDB, Parquet), WebAuthn passkeys, OIDC SSO, SCIM 2.0, pgvector schema RAG, Slack/Teams report delivery, PPTX slide export, Locust load tests, and Kubernetes Helm charts remain open for review.
