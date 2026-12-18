import pyotp


def test_register_verify_login_refresh_and_logout(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "admin@querycraft.io", "full_name": "Admin User", "password": "StrongPassword123!"},
    )
    assert reg.status_code == 201
    data = reg.json()
    assert data["user"]["role"] == "admin"
    assert data["user"]["is_verified"] is False

    verify = client.post("/api/v1/auth/verify-email", json={"token": data["verification_token"]})
    assert verify.status_code == 200
    assert verify.json()["is_verified"] is True

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@querycraft.io", "password": "StrongPassword123!"},
    )
    assert login.status_code == 200
    tokens = login.json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    # Check active sessions
    sessions = client.get("/api/v1/auth/sessions", headers=headers)
    assert sessions.status_code == 200
    assert len(sessions.json()) == 1

    # Rotate refresh token
    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refreshed.status_code == 200
    new_tokens = refreshed.json()
    assert new_tokens["refresh_token"] != tokens["refresh_token"]

    # Reusing old refresh token must fail
    replay = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert replay.status_code == 401

    # Logout revokes the new refresh token
    logout = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": new_tokens["refresh_token"]},
        headers={"Authorization": f"Bearer {new_tokens['access_token']}"},
    )
    assert logout.status_code == 204


def test_mfa_enrollment_and_login_enforcement(client):
    client.post(
        "/api/v1/auth/register",
        json={"email": "mfa@querycraft.io", "full_name": "MFA User", "password": "StrongPassword123!"},
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "mfa@querycraft.io", "password": "StrongPassword123!"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    setup = client.post("/api/v1/auth/mfa/setup", headers=headers)
    assert setup.status_code == 200
    secret = setup.json()["secret"]
    code = pyotp.TOTP(secret).now()

    enable = client.post("/api/v1/auth/mfa/enable", json={"code": code}, headers=headers)
    assert enable.status_code == 200
    assert enable.json()["mfa_enabled"] is True

    # Login without MFA fails
    no_mfa = client.post(
        "/api/v1/auth/login",
        json={"email": "mfa@querycraft.io", "password": "StrongPassword123!"},
    )
    assert no_mfa.status_code == 401

    # Login with valid TOTP succeeds
    with_mfa = client.post(
        "/api/v1/auth/login",
        json={"email": "mfa@querycraft.io", "password": "StrongPassword123!", "mfa_code": pyotp.TOTP(secret).now()},
    )
    assert with_mfa.status_code == 200


def test_password_reset_and_rbac_permissions(client):
    client.post(
        "/api/v1/auth/register",
        json={"email": "first@querycraft.io", "full_name": "First", "password": "StrongPassword123!"},
    )
    client.post(
        "/api/v1/auth/register",
        json={"email": "second@querycraft.io", "full_name": "Second", "password": "StrongPassword123!"},
    )
    login2 = client.post(
        "/api/v1/auth/login",
        json={"email": "second@querycraft.io", "password": "StrongPassword123!"},
    )
    h2 = {"Authorization": f"Bearer {login2.json()['access_token']}"}
    perms = client.get("/api/v1/account/permissions", headers=h2)
    assert perms.status_code == 200
    assert perms.json()["role"] == "analyst"
    assert "queries:execute" in perms.json()["permissions"]
    assert "admin:manage" not in perms.json()["permissions"]

    reset_req = client.post("/api/v1/auth/password-reset/request", json={"email": "second@querycraft.io"})
    assert reset_req.status_code == 200
    token = reset_req.json()["reset_token"]
    confirm = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": token, "new_password": "NewStrongPassword456!"},
    )
    assert confirm.status_code == 200

    relogin = client.post(
        "/api/v1/auth/login",
        json={"email": "second@querycraft.io", "password": "NewStrongPassword456!"},
    )
    assert relogin.status_code == 200
