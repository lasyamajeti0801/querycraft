import sqlite3

from app.models.datasource import DataSource
from app.security.db_permissions import enforce_full_security_pipeline


def test_security_hardening_sqli_prompt_and_db_permissions(client, tmp_path):
    client.post(
        "/api/v1/auth/register",
        json={"email": "sec@querycraft.io", "full_name": "SecOps", "password": "StrongPassword123!"},
    )
    tok = client.post(
        "/api/v1/auth/login",
        json={"email": "sec@querycraft.io", "password": "StrongPassword123!"},
    ).json()["access_token"]
    h = {"Authorization": f"Bearer {tok}"}
    org = client.post("/api/v1/workspaces/organizations", json={"name": "SecOrg"}, headers=h).json()
    ws = client.post("/api/v1/workspaces", json={"organization_id": org["id"], "name": "SecWS"}, headers=h).json()
    wh = {**h, "X-Workspace-Id": ws["id"]}

    db_file = tmp_path / "sec.db"
    conn = sqlite3.connect(db_file)
    conn.execute("CREATE TABLE users_data (id INTEGER, ssn TEXT, region TEXT)")
    conn.execute("INSERT INTO users_data VALUES (1, '999-99-9999', 'EU')")
    conn.commit()
    conn.close()

    ds = client.post(
        "/api/v1/datasources",
        json={"name": "SecDB", "db_type": "sqlite", "database_name": str(db_file)},
        headers=wh,
    ).json()

    # Mutating SQL blocked at API level with 403
    for payload_sql in [
        "DROP TABLE users_data;",
        "DELETE FROM users_data;",
        "INSERT INTO users_data VALUES (2, '000', 'NA');",
        "UPDATE users_data SET region = 'XX';",
        "ALTER TABLE users_data ADD COLUMN x TEXT;",
        "SELECT * FROM users_data; DROP TABLE users_data;",
    ]:
        res = client.post(
            "/api/v1/queries/execute",
            json={"datasource_id": ds["id"], "sql": payload_sql},
            headers=wh,
        )
        assert res.status_code == 403

    # Security audit logs must have recorded these blocked attempts
    logs = client.get("/api/v1/security/audit-logs", headers=wh)
    assert logs.status_code == 200
    assert len(logs.json()) >= 6

    # Non-read-only DataSource record is rejected by deterministic DB permission gate
    unsafe_ds = DataSource(
        workspace_id=ws["id"],
        name="Unsafe",
        db_type="sqlite",
        read_only_enforced=False,
        created_by="u1",
    )
    decision = enforce_full_security_pipeline("SELECT 1", unsafe_ds)
    assert decision.allowed is False
    assert decision.read_only_db_enforced is False
