def test_admin_rbac_settings_and_monitoring(client, db_session):
    from app.services.telemetry_service import record_ai_usage

    client.post(
        "/api/v1/auth/register",
        json={"email": "super@querycraft.io", "full_name": "Super Admin", "password": "StrongPassword123!"},
    )
    client.post(
        "/api/v1/auth/register",
        json={"email": "regular@querycraft.io", "full_name": "Regular Analyst", "password": "StrongPassword123!"},
    )
    admin_tok = client.post(
        "/api/v1/auth/login",
        json={"email": "super@querycraft.io", "password": "StrongPassword123!"},
    ).json()["access_token"]
    analyst_tok = client.post(
        "/api/v1/auth/login",
        json={"email": "regular@querycraft.io", "password": "StrongPassword123!"},
    ).json()["access_token"]

    ah = {"Authorization": f"Bearer {admin_tok}"}
    nh = {"Authorization": f"Bearer {analyst_tok}"}

    # Analyst cannot access admin users list
    assert client.get("/api/v1/admin/users", headers=nh).status_code == 403

    # Admin can manage users, settings, AI telemetry, and health
    users = client.get("/api/v1/admin/users", headers=ah)
    assert users.status_code == 200
    assert len(users.json()) == 2

    record_ai_usage(db_session, "ws-1", users.json()[0]["id"], "fallback", "det-v1", tokens_used=250)
    usage = client.get("/api/v1/admin/ai-usage", headers=ah)
    assert usage.status_code == 200
    assert usage.json()["total_tokens"] == 250

    upsert = client.put(
        "/api/v1/admin/settings",
        json={"key": "max_export_rows", "value": 5000, "description": "Global cap"},
        headers=ah,
    )
    assert upsert.status_code == 200

    health = client.get("/api/v1/monitoring/health", headers=ah)
    assert health.status_code == 200
    assert health.json()["status"] == "healthy"

    metrics = client.get("/api/v1/monitoring/metrics")
    assert metrics.status_code == 200
    assert b"querycraft_queries_total" in metrics.content
