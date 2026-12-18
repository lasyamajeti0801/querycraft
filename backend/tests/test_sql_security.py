from app.security.column_policy import redact_sensitive_columns
from app.security.complexity import enforce_complexity_and_limit
from app.security.injection_guard import check_sql_injection_and_mutations
from app.security.sql_validator import validate_read_only_sql


def test_ddl_dml_and_injection_blocked():
    for bad in [
        "DROP TABLE users;",
        "DELETE FROM orders WHERE 1=1;",
        "UPDATE users SET role='admin';",
        "INSERT INTO logs VALUES (1);",
        "ALTER TABLE orders ADD COLUMN x INT;",
        "SELECT * FROM orders; DROP TABLE users;",
        "SELECT * FROM orders WHERE id = 1 OR SLEEP(5)",
    ]:
        inj = check_sql_injection_and_mutations(bad)
        ast = validate_read_only_sql(bad)
        assert (inj.safe and ast.valid) is False


def test_complexity_and_row_limit_enforcement():
    res = enforce_complexity_and_limit("SELECT id, region FROM orders", max_rows=250)
    assert res.allowed is True
    assert "LIMIT 250" in res.enforced_sql.upper()

    over = enforce_complexity_and_limit("SELECT id FROM orders LIMIT 99999", max_rows=500)
    assert "LIMIT 500" in over.enforced_sql.upper()

    many_joins = "SELECT * FROM a " + " ".join(f"JOIN t{i} ON a.id = t{i}.id" for i in range(8))
    blocked = enforce_complexity_and_limit(many_joins, max_joins=4)
    assert blocked.allowed is False


def test_sensitive_column_redaction():
    rows = [{"id": 1, "email": "a@b.com", "password_hash": "secret123", "ssn": "123-45-6789"}]
    redacted, cols = redact_sensitive_columns(["id", "email", "password_hash", "ssn"], rows, role="analyst")
    assert set(cols) == {"password_hash", "ssn"}
    assert redacted[0]["password_hash"] == "***REDACTED***"
    assert redacted[0]["ssn"] == "***REDACTED***"

    admin_rows, admin_cols = redact_sensitive_columns(["id", "ssn"], rows, role="admin")
    assert admin_cols == []
    assert admin_rows[0]["ssn"] == "123-45-6789"
