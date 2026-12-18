import sqlite3


def test_full_enterprise_nl_to_sql_to_analytics_e2e(client, tmp_path):
    # 1. Register & login
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "cfo@enterprise.io", "full_name": "Enterprise CFO", "password": "StrongPassword123!"},
    ).json()
    client.post("/api/v1/auth/verify-email", json={"token": reg["verification_token"]})
    tok = client.post(
        "/api/v1/auth/login",
        json={"email": "cfo@enterprise.io", "password": "StrongPassword123!"},
    ).json()["access_token"]
    h = {"Authorization": f"Bearer {tok}"}

    # 2. Organization & workspace
    org = client.post("/api/v1/workspaces/organizations", json={"name": "Global Holdings"}, headers=h).json()
    ws = client.post("/api/v1/workspaces", json={"organization_id": org["id"], "name": "Exec BI"}, headers=h).json()
    wh = {**h, "X-Workspace-Id": ws["id"]}

    # 3. Connect sample SQLite database
    db_file = tmp_path / "enterprise.db"
    conn = sqlite3.connect(db_file)
    conn.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, region TEXT, revenue REAL, order_date TEXT)")
    conn.executemany(
        "INSERT INTO orders VALUES (?, ?, ?, ?)",
        [
            (1, "North America", 12000.0, "2026-01-10"),
            (2, "EMEA", 9500.0, "2026-01-15"),
            (3, "North America", 15000.0, "2026-02-12"),
            (4, "APAC", 8400.0, "2026-02-20"),
        ],
    )
    conn.commit()
    conn.close()

    ds = client.post(
        "/api/v1/datasources",
        json={"name": "Enterprise Warehouse", "db_type": "sqlite", "database_name": str(db_file)},
        headers=wh,
    ).json()
    assert client.post(f"/api/v1/datasources/{ds['id']}/test", headers=wh).json()["healthy"] is True

    # 4. NL -> SQL generation & Assistant turn
    gen = client.post(
        "/api/v1/sql/generate",
        json={"question": "Show total revenue by region", "datasource_id": ds["id"], "target_dialect": "sqlite"},
        headers=wh,
    )
    assert gen.status_code == 200
    sql = gen.json()["sql"]
    assert "SUM(" in sql.upper()

    # 5. Execute query securely + verify caching on repeat
    exec1 = client.post(
        "/api/v1/queries/execute",
        json={"datasource_id": ds["id"], "sql": sql},
        headers=wh,
    )
    assert exec1.status_code == 200
    rows = exec1.json()["pagination"]["items"]
    cols = exec1.json()["columns"]
    assert len(rows) == 3
    assert exec1.json()["execution"]["cache_hit"] is False

    exec2 = client.post(
        "/api/v1/queries/execute",
        json={"datasource_id": ds["id"], "sql": sql},
        headers=wh,
    )
    assert exec2.status_code == 200
    assert exec2.json()["execution"]["cache_hit"] is True

    # 6. Analytics & AI Insights
    analysis = client.post(
        "/api/v1/analytics/analyze",
        json={"columns": cols, "rows": rows, "question": "Show total revenue by region"},
        headers=wh,
    )
    assert analysis.status_code == 200
    assert len(analysis.json()["chart_recommendations"]) >= 1
    assert len(analysis.json()["insights"]["observed_data"]) >= 2

    # 7. Export PDF & CSV
    pdf = client.post(
        "/api/v1/reports/export",
        json={"title": "Regional Revenue", "export_format": "pdf", "columns": cols, "rows": rows},
        headers=wh,
    )
    assert pdf.status_code == 200
    assert pdf.content[:4] == b"%PDF"
