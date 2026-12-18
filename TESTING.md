# QueryCraft Testing Strategy & Verification

## Test Suites

### 1. Backend Pytest Suite (`backend/tests/`)
Run from `backend/`:
```bash
pytest -v
```
Verified test modules covering all core functional and security requirements:
- `test_auth.py`: User registration, email verification, login, JWT refresh token rotation & replay protection, TOTP MFA enrollment/enforcement, password reset, and RBAC permissions.
- `test_tenant_isolation.py`: Multi-tenant workspace isolation (`X-Workspace-Id` 403 enforcement), team invitations, and role boundaries.
- `test_datasources.py`: Fernet credential encryption roundtrip, SQLite connector health & schema discovery, CSV upload profiling (missing values, duplicate detection, versioning).
- `test_nlp.py`: Prompt injection rejection, NL intent & ambiguity classification, schema linking, and conversational assistant endpoints.
- `test_text_to_sql.py`: JOIN, GROUP BY, CTE, `DENSE_RANK` window function, scalar subquery, period-over-period comparative SQL, dialect transpilation, explanation, and self-correction.
- `test_sql_security.py`: DDL/DML blocking, stacked SQLi prevention, JOIN/row limit enforcement, and sensitive column masking.
- `test_security_suite.py`: End-to-end API rejection of mutating SQL, security audit logging, and DB-level read-only permission enforcement.
- `test_analytics.py`: Visualization recommendation, pivot tables, z-score anomaly detection, linear forecasting, and Observed Data vs. AI Interpretations separation.
- `test_dashboards.py`: Dashboard templates, CRUD, widget resizing, and sharing permissions.
- `test_reports.py`: CSV, JSON, Excel (XLSX), and PDF export integrity plus scheduled report delivery.
- `test_admin.py`: Admin RBAC enforcement, AI token telemetry, system settings, and Prometheus metrics.
- `test_e2e_api.py`: Full end-to-end NL-to-SQL-to-Execution-to-Analytics-to-PDF workflow.
- `test_performance.py`: 2,000-row read-only SQLite throughput and Pandas/NumPy summary latency benchmark.

Latest verified run: **23 passed** (0 failed).

### 2. Frontend Unit & Accessibility Tests (`frontend/src/__tests__/`)
Run from `frontend/`:
```bash
npm run build && npm test
```
Verified:
- `tsc && vite build` production bundle succeeds cleanly.
- `AppShell.test.tsx` (2 tests): Verifies accessible `navigation`, `searchbox`, and sidebar toggle landmarks plus `InsightsPanel` Observed Data vs. AI Interpretations badges.

### 3. Playwright E2E Smoke Suite (`frontend/e2e/`)
Configured in `frontend/playwright.config.ts` (`smoke.spec.ts`). Run against a live dev/staging server with `npm run test:e2e`.
