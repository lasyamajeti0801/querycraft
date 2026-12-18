def test_dashboard_crud_widgets_templates_and_sharing(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "dash@querycraft.io", "full_name": "Dash Owner", "password": "StrongPassword123!"},
    ).json()
    tok = client.post(
        "/api/v1/auth/login",
        json={"email": "dash@querycraft.io", "password": "StrongPassword123!"},
    ).json()["access_token"]
    h = {"Authorization": f"Bearer {tok}"}
    org = client.post("/api/v1/workspaces/organizations", json={"name": "DashOrg"}, headers=h).json()
    ws = client.post("/api/v1/workspaces", json={"organization_id": org["id"], "name": "DashWS"}, headers=h).json()
    wh = {**h, "X-Workspace-Id": ws["id"]}

    tpls = client.get("/api/v1/dashboards/templates", headers=wh)
    assert tpls.status_code == 200
    assert len(tpls.json()) >= 3

    from_tpl = client.post("/api/v1/dashboards/templates/executive_overview", headers=wh)
    assert from_tpl.status_code == 201
    dash_id = from_tpl.json()["id"]
    assert len(from_tpl.json()["widgets"]) == 3

    widget_id = from_tpl.json()["widgets"][0]["id"]
    resized = client.patch(
        f"/api/v1/dashboards/{dash_id}/widgets/{widget_id}",
        json={"grid_w": 12, "grid_h": 6},
        headers=wh,
    )
    assert resized.status_code == 200
    assert resized.json()["grid_w"] == 12

    shared = client.post(
        f"/api/v1/dashboards/{dash_id}/share",
        json={"user_id": reg["user"]["id"], "permission": "edit"},
        headers=wh,
    )
    assert shared.status_code == 201
