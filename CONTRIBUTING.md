# Contributing to QueryCraft

Thank you for contributing to QueryCraft! Please follow these engineering standards for all pull requests.

## Branch & Commit Conventions
- Create descriptive feature branches from `main` (e.g., `feat/sql-security-validator`, `fix/tenant-isolation-filter`, `test/auth-integration`).
- Follow **Conventional Commits**:
  - `feat:` new functionality
  - `fix:` bug fixes
  - `test:` automated tests
  - `refactor:` internal code improvements without behavior changes
  - `docs:` documentation updates
  - `build:` Docker, packaging, dependencies
  - `ci:` CI/CD workflows
  - `perf:` performance optimizations
  - `chore:` repository maintenance

## Security Standards
- Never commit secrets, API keys, database credentials, or tokens.
- All database queries generated or executed on user data sources must remain strictly read-only and pass through the SQLGlot AST security validator.
- Every tenant-scoped endpoint and database query must enforce workspace isolation.

## Verification Checklist
1. Run backend tests: `pytest` inside `backend/`.
2. Run frontend typecheck & tests: `npm run build && npm test` inside `frontend/`.
3. Ensure new endpoints are documented and covered by automated tests.
