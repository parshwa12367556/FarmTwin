"""API tests: login, logout, refresh, profile, password workflows, sessions."""

from __future__ import annotations

from tests.conftest import PASSWORD, auth_headers, login


def test_login_success_and_me(client, seed_users):
    response = login(client, "adminuser")
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["expires_in"] > 0
    assert body["user"]["username"] == "adminuser"
    assert body["user"]["role"] == "administrator"
    assert "users:create" in body["user"]["permissions"]
    assert "password" not in body["user"]
    assert "password_hash" not in body["user"]

    me = client.get("/api/v1/auth/me", headers=auth_headers(body["access_token"]))
    assert me.status_code == 200
    assert me.json()["username"] == "adminuser"


def test_invalid_login_generic_error(client, seed_users):
    wrong_password = login(client, "adminuser", "WrongPass!2026")
    unknown_user = login(client, "nobodyhere", "WrongPass!2026")
    assert wrong_password.status_code == 401
    assert unknown_user.status_code == 401
    assert wrong_password.json() == unknown_user.json() == {"error": "invalid_credentials"}


def test_me_requires_token(client, seed_users):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert response.json() == {"error": "unauthorized"}


def test_logout_revokes_access_and_refresh(client, seed_users):
    token = login(client, "vieweruser").json()["access_token"]
    refresh_token = login(client, "vieweruser").json()["refresh_token"]
    logout = client.post("/api/v1/auth/logout", headers=auth_headers(token))
    assert logout.status_code == 200
    assert client.get("/api/v1/auth/me", headers=auth_headers(token)).status_code == 401
    # The first session was revoked; its refresh token must also fail.
    first_refresh = login(client, "vieweruser").json()
    # Logout first login's session is separate; check the specific revoked one:
    revoked_refresh = client.post(
        "/api/v1/auth/refresh", json={"refresh_token": refresh_token}
    )
    # refresh_token belongs to a second (still active) session, so it works; now logout that session
    assert revoked_refresh.status_code == 200
    new_refresh = revoked_refresh.json()["refresh_token"]
    new_access = revoked_refresh.json()["access_token"]
    client.post("/api/v1/auth/logout", headers=auth_headers(new_access))
    after_logout = client.post(
        "/api/v1/auth/refresh", json={"refresh_token": new_refresh}
    )
    assert after_logout.status_code == 401


def test_refresh_rotation_and_old_token_rejected(client, seed_users):
    tokens = login(client, "vieweruser").json()
    old_refresh = tokens["refresh_token"]
    rotated = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert rotated.status_code == 200
    assert rotated.json()["refresh_token"] != old_refresh
    reuse = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert reuse.status_code == 401


def test_session_list_and_revoke_own_session(client, seed_users):
    first = login(client, "vieweruser").json()
    second = login(client, "vieweruser").json()
    sessions = client.get(
        "/api/v1/auth/sessions", headers=auth_headers(first["access_token"])
    )
    assert sessions.status_code == 200
    body = sessions.json()
    assert body["total"] == 2
    items = body["items"]
    current = [item for item in items if item["is_current"]]
    assert len(current) == 1
    other_id = [item["id"] for item in items if not item["is_current"]][0]
    revoke = client.delete(
        f"/api/v1/auth/sessions/{other_id}",
        headers=auth_headers(first["access_token"]),
    )
    assert revoke.status_code == 200
    # Revoked session's access token no longer works.
    assert (
        client.get(
            "/api/v1/auth/me", headers=auth_headers(second["access_token"])
        ).status_code
        == 401
    )


def test_password_change_revokes_sessions(client, seed_users):
    tokens = login(client, "vieweruser").json()
    response = client.post(
        "/api/v1/auth/password/change",
        headers=auth_headers(tokens["access_token"]),
        json={"current_password": PASSWORD, "new_password": "NewStrongPass!2027"},
    )
    assert response.status_code == 200
    assert (
        client.get(
            "/api/v1/auth/me", headers=auth_headers(tokens["access_token"])
        ).status_code
        == 401
    )
    assert login(client, "vieweruser", PASSWORD).status_code == 401
    assert login(client, "vieweruser", "NewStrongPass!2027").status_code == 200


def test_password_change_requires_current_password_and_policy(client, seed_users):
    tokens = login(client, "vieweruser").json()
    wrong = client.post(
        "/api/v1/auth/password/change",
        headers=auth_headers(tokens["access_token"]),
        json={"current_password": "WrongPass!2026", "new_password": "NewStrongPass!2027"},
    )
    assert wrong.status_code == 403
    weak = client.post(
        "/api/v1/auth/password/change",
        headers=auth_headers(tokens["access_token"]),
        json={"current_password": PASSWORD, "new_password": "short"},
    )
    assert weak.status_code == 422
    reuse = client.post(
        "/api/v1/auth/password/change",
        headers=auth_headers(tokens["access_token"]),
        json={"current_password": PASSWORD, "new_password": PASSWORD},
    )
    assert reuse.status_code == 422


def test_password_reset_flow_single_use(client, seed_users):
    forgot = client.post(
        "/api/v1/auth/password/forgot", json={"username": "vieweruser"}
    )
    assert forgot.status_code == 200
    token = forgot.json()["reset_token"]
    assert token
    unknown = client.post(
        "/api/v1/auth/password/forgot", json={"username": "unknownuser"}
    )
    assert unknown.status_code == 200
    assert unknown.json()["message"] == forgot.json()["message"]
    assert unknown.json()["reset_token"] is None

    reset = client.post(
        "/api/v1/auth/password/reset",
        json={"token": token, "new_password": "ResetPass!2028"},
    )
    assert reset.status_code == 200
    reuse = client.post(
        "/api/v1/auth/password/reset",
        json={"token": token, "new_password": "OtherPass!2029"},
    )
    assert reuse.status_code == 401
    assert reuse.json() == {"error": "invalid_reset_token"}
    assert login(client, "vieweruser", "ResetPass!2028").status_code == 200


def test_password_reset_rejects_bad_token_and_password_reuse(client, seed_users):
    bad = client.post(
        "/api/v1/auth/password/reset",
        json={"token": "x" * 40, "new_password": "ResetPass!2028"},
    )
    assert bad.status_code == 401
    token = client.post(
        "/api/v1/auth/password/forgot", json={"username": "vieweruser"}
    ).json()["reset_token"]
    reuse_old = client.post(
        "/api/v1/auth/password/reset",
        json={"token": token, "new_password": PASSWORD},
    )
    assert reuse_old.status_code == 422


def test_session_limit_enforced(client, seed_users):
    from app.core.config import get_settings

    settings = get_settings()
    tokens = [login(client, "vieweruser").json()["access_token"] for _ in range(settings.max_sessions_per_user + 1)]
    # The oldest session is revoked when the limit is exceeded.
    assert client.get("/api/v1/auth/me", headers=auth_headers(tokens[0])).status_code == 401
    assert client.get("/api/v1/auth/me", headers=auth_headers(tokens[-1])).status_code == 200
