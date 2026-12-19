# QueryCraft API Documentation

Base URL: `/api/v1` (Interactive OpenAPI docs available at `/docs` and `/redoc`).

## Authentication & Account
- `POST /api/v1/auth/register` — Register user and return email verification token.
- `POST /api/v1/auth/verify-email` — Confirm email verification token.
- `POST /api/v1/auth/login` — Authenticate credentials (+ optional `mfa_code`) and issue JWT access & refresh tokens.
- `POST /api/v1/auth/refresh` — Rotate refresh token.
- `POST /api/v1/auth/logout` — Revoke current session.
- `GET /api/v1/auth/sessions`, `DELETE /api/v1/auth/sessions/{id}` — Manage sessions.
- `POST /api/v1/auth/password-reset/request`, `POST /api/v1/auth/password-reset/confirm`
- `POST /api/v1/auth/mfa/setup`, `/mfa/enable`, `/mfa/disable`
- `GET /api/v1/account/me`, `PATCH /api/v1/account/me`, `GET /api/v1/account/permissions`

## Workspaces & Multi-Tenancy
- `POST /api/v1/workspaces/organizations`, `GET /api/v1/workspaces/organizations`
- `POST /api/v1/workspaces`, `GET /api/v1/workspaces`, `GET /api/v1/workspaces/current`, `PATCH /api/v1/workspaces/current/settings`
- `POST /api/v1/workspaces/departments`, `GET /api/v1/workspaces/departments`
- `GET /api/v1/workspaces/members`, `PATCH /api/v1/workspaces/members/{id}`
- `POST /api/v1/workspaces/invitations`, `POST /api/v1/workspaces/invitations/accept`

## Data Sources & Datasets
- `POST /api/v1/datasources`, `GET /api/v1/datasources`, `POST /api/v1/datasources/{id}/test`, `GET /api/v1/datasources/{id}/schema`, `DELETE /api/v1/datasources/{id}`
- `POST /api/v1/datasets/upload`, `GET /api/v1/datasets`, `GET /api/v1/datasets/{id}/versions`, `DELETE /api/v1/datasets/{id}`

## AI Assistant & Text-to-SQL
- `POST /api/v1/assistant/providers`, `GET /api/v1/assistant/providers`, `GET /api/v1/assistant/suggestions`
- `POST /api/v1/assistant/ask`, `POST /api/v1/assistant/ask/stream` (SSE), `GET /api/v1/assistant/conversations`, `POST /api/v1/assistant/conversations/{id}/save`
- `POST /api/v1/sql/generate`, `POST /api/v1/sql/transpile`, `POST /api/v1/sql/explain`, `POST /api/v1/sql/correct`

## SQL Security, Execution, Analytics & Dashboards
- `POST /api/v1/security/validate-sql`, `POST /api/v1/security/approvals`, `GET /api/v1/security/approvals`, `POST /api/v1/security/approvals/{id}/decide`, `GET /api/v1/security/audit-logs`
- `POST /api/v1/queries/execute`, `POST /api/v1/queries/explain`, `POST /api/v1/queries/{id}/cancel`, `GET /api/v1/queries/history`, `GET /api/v1/queries/{id}`, `DELETE /api/v1/queries/cache/{datasource_id}`
- `POST /api/v1/analytics/analyze`, `POST /api/v1/analytics/pivot`
- `GET /api/v1/dashboards/templates`, `POST /api/v1/dashboards/templates/{key}`, `POST /api/v1/dashboards`, `GET /api/v1/dashboards`, `PATCH /api/v1/dashboards/{id}`, `POST /api/v1/dashboards/{id}/widgets`, `PATCH /api/v1/dashboards/{id}/widgets/{wid}`, `POST /api/v1/dashboards/{id}/share`

## Reporting, Admin & Monitoring
- `GET /api/v1/reports/templates`, `POST /api/v1/reports/export`, `POST /api/v1/reports/schedules`, `GET /api/v1/reports/schedules`, `POST /api/v1/reports/schedules/{id}/run`, `GET /api/v1/reports/history`
- `GET /api/v1/admin/users`, `PATCH /api/v1/admin/users/{id}`, `GET /api/v1/admin/organizations`, `GET /api/v1/admin/roles`, `GET /api/v1/admin/datasources`, `GET /api/v1/admin/ai-usage`, `GET /api/v1/admin/audit-logs`, `PUT/GET /api/v1/admin/settings`
- `GET /api/v1/health`, `/health/live`, `/health/ready`, `GET /api/v1/monitoring/health`, `GET /api/v1/monitoring/metrics`
