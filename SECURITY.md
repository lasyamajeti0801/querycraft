# QueryCraft Security Architecture & Controls

## Defense-in-Depth SQL Security
QueryCraft **never** relies on AI prompts alone for security decisions. Every query passes through a deterministic multi-stage enforcement pipeline:
1. **Prompt Injection Guard (`app/ai/prompt_guard.py`):** Rejects jailbreak, system-prompt extraction, and inline SQL override instructions before LLM/NLP processing.
2. **Injection & Mutation Guard (`app/security/injection_guard.py`):** Blocks stacked statements (`;`), DDL/DML keywords (`DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, `TRUNCATE`, `ATTACH`), and time-based SQLi (`SLEEP`, `WAITFOR`).
3. **SQLGlot AST Read-Only Validator (`app/security/sql_validator.py`):** Parses SQL into an AST and permits only a single `SELECT` or `UNION` root expression.
4. **Complexity & Resource Caps (`app/security/complexity.py`):** Bounds JOIN depth (`sql_max_joins`), subquery nesting (`sql_max_subquery_depth`), and enforces/injects `LIMIT`.
5. **Database-Level Read-Only Guards (`app/connectors/sql_connectors.py`):** Applies `SET SESSION CHARACTERISTICS AS TRANSACTION READ ONLY` (PostgreSQL), `SET SESSION TRANSACTION READ ONLY` (MySQL), and `PRAGMA query_only = ON` / `mode=ro` URI (SQLite), alongside execution timeouts.
6. **Sensitive Column Redaction (`app/security/column_policy.py`):** Automatically masks PII/secret columns (`password`, `ssn`, `api_key`, `credit_card`, `salary`) for non-admin users.

## Application & Secret Security
- Passwords hashed with `bcrypt` (12 rounds).
- Connector passwords/URIs encrypted at rest using `cryptography.fernet`.
- JWT access tokens + single-use rotated refresh tokens + TOTP MFA.
- HTTP security headers (`CSP`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `HSTS` in production) and rate limiting.
