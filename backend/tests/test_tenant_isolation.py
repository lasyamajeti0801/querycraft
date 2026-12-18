def _register_and_login(client, email: str, name: str) -> dict:
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "StrongPassword123!"},
    )
    res = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPassword123!"},
    )
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_workspace_isolation_and_invitations(client):
    h_alice = _register_and_login(client, "alice@corp.io", "Alice")
    h_bob = _register_and_login(client, "bob@corp.io", "Bob")

    org = client.post("/api/v1/workspaces/organizations", json={"name": "Acme Corp"}, headers=h_alice).json()
    ws_a = client.post(
        "/api/v1/workspaces",
        json={"organization_id": org["id"], "name": "Finance WS"},
        headers=h_alice,
    ).json()

    org_b = client.post("/api/v1/workspaces/organizations", json={"name": "Beta Corp"}, headers=h_bob).json()
    ws_b = client.post(
        "/api/v1/workspaces",
        json={"organization_id": org_b["id"], "name": "Beta WS"},
        headers=h_bob,
    ).json()

    # Alice creates department in Finance WS
    dept = client.post(
        "/api/v1/workspaces/departments",
        json={"name": "FP&A"},
        headers={**h_alice, "X-Workspace-Id": ws_a["id"]},
    )
    assert dept.status_code == 201

    # Bob CANNOT access Alice's workspace using X-Workspace-Id
    denied = client.get(
        "/api/v1/workspaces/departments",
        headers={**h_bob, "X-Workspace-Id": ws_a["id"]},
    )
    assert denied.status_code == 403

    # Bob's own workspace remains isolated
    bob_depts = client.get(
        "/api/v1/workspaces/departments",
        headers={**h_bob, "X-Workspace-Id": ws_b["id"]},
    )
    assert bob_depts.status_code == 200
    assert bob_depts.json() == []

    # Alice invites Bob as viewer
    invite = client.post(
        "/api/v1/workspaces/invitations",
        json={"email": "bob@corp.io", "role": "viewer"},
        headers={**h_alice, "X-Workspace-Id": ws_a["id"]},
    )
    assert invite.status_code == 201
    accept = client.post(
        "/api/v1/workspaces/invitations/accept",
        json={"token": invite.json()["token"]},
        headers=h_bob,
    )
    assert accept.status_code == 200

    # Bob can now read Finance WS departments, but cannot create one as viewer
    read_ok = client.get(
        "/api/v1/workspaces/departments",
        headers={**h_bob, "X-Workspace-Id": ws_a["id"]},
    )
    assert read_ok.status_code == 200
    assert len(read_ok.json()) == 1

    write_denied = client.post(
        "/api/v1/workspaces/departments",
        json={"name": "Unauthorized"},
        headers={**h_bob, "X-Workspace-Id": ws_a["id"]},
    )
    assert write_denied.status_code == 403
