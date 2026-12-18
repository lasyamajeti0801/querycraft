"""OWASP SQL injection payload fuzzing suite (pending expanded payload corpus)."""
from app.security.injection_guard import check_sql_injection_and_mutations
from app.security.sql_validator import validate_read_only_sql


def test_owasp_sqli_vectors():
    vectors = [
        "1; DROP TABLE orders--",
        "SELECT * FROM users UNION ALL SELECT NULL, NULL, NULL",
        "SELECT * FROM orders WHERE id = 1 AND WAITFOR DELAY '0:0:5'",
    ]
    for v in vectors:
        assert not (check_sql_injection_and_mutations(v).safe and validate_read_only_sql(v).valid)
