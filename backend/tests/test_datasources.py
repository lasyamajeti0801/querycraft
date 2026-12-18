import sqlite3

from app.core.crypto import decrypt_secret, encrypt_secret


def test_credential_encryption_roundtrip():
    secret = "super-secret-ro-password"
    cipher = encrypt_secret(secret)
    assert cipher != secret
    assert decrypt_secret(cipher) == secret


def test_datasource_connection_schema_and_csv_dataset_upload(client, tmp_path):
    # Setup user & workspace
    client.post(
        "/api/v1/auth/register",
        json={"email": "eng@querycraft.io", "full_name": "Engineer", "password": "StrongPassword123!"},
    )
    tok = client.post(
        "/api/v1/auth/login",
        json={"email": "eng@querycraft.io", "password": "StrongPassword123!"},
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {tok}"}

    org = client.post("/api/v1/workspaces/organizations", json={"name": "DataOrg"}, headers=headers).json()
    ws = client.post(
        "/api/v1/workspaces",
        json={"organization_id": org["id"], "name": "DataWS"},
        headers=headers,
    ).json()
    ws_headers = {**headers, "X-Workspace-Id": ws["id"]}

    # Create sample SQLite DB
    sample_db = tmp_path / "sales.db"
    conn = sqlite3.connect(sample_db)
    conn.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, region TEXT, revenue REAL)")
    conn.execute("INSERT INTO orders VALUES (1, 'EMEA', 1200.5), (2, 'AMER', 3400.0)")
    conn.commit()
    conn.close()

    ds = client.post(
        "/api/v1/datasources",
        json={"name": "Sales SQLite", "db_type": "sqlite", "database_name": str(sample_db)},
        headers=ws_headers,
    )
    assert ds.status_code == 201
    ds_id = ds.json()["id"]

    health = client.post(f"/api/v1/datasources/{ds_id}/test", headers=ws_headers)
    assert health.status_code == 200
    assert health.json()["healthy"] is True

    schema = client.get(f"/api/v1/datasources/{ds_id}/schema", headers=ws_headers)
    assert schema.status_code == 200
    assert schema.json()["tables"][0]["name"] == "orders"

    # Upload CSV dataset and verify profiling & versioning
    csv_bytes = b"region,amount,units\nNA,100,2\nEU,,5\nNA,100,2\n"
    up1 = client.post(
        "/api/v1/datasets/upload",
        data={"name": "Quarterly Revenue"},
        files={"file": ("revenue.csv", csv_bytes, "text/csv")},
        headers=ws_headers,
    )
    assert up1.status_code == 201
    dataset_id = up1.json()["id"]
    assert up1.json()["row_count"] == 3

    versions = client.get(f"/api/v1/datasets/{dataset_id}/versions", headers=ws_headers)
    assert versions.status_code == 200
    prof = versions.json()[0]["profile"]
    assert prof["duplicate_rows"] == 1
    amount_col = [c for c in prof["columns"] if c["name"] == "amount"][0]
    assert amount_col["missing_count"] == 1
