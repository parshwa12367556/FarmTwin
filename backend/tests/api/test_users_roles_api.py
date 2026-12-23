"""API tests: user, role and permission management endpoints."""

from __future__ import annotations

from tests.conftest import PASSWORD, auth_headers, login


def _admin_headers(client):
    return auth_headers(login(client, "adminuser").json()["access_token"])


def test_admin_creates_and_manages_user(client, seed_users):
    headers = _admin_headers(client)
    created = client.post(
        "/api/v1/users",
        headers=headers,
        json={
            "username": "newoperator",
            "email": "newoperator@example.com",
            "full_name": "New Operator",
            "password": "StrongPass!2026",
            "role": "operator",
        },
    )
    assert created.status_code == 201
    body = created.json()
    assert body["username"] == "newoperator"
    assert body["role"] == "operator"
    assert body["status"] == "active"
    assert "password" not in body and "password_hash" not in body
    user_id = body["id"]

    duplicate = client.post(
        "/api/v1/users",
        headers=headers,
        json={"username": "NEWOPERATOR", "password": "StrongPass!2026", "role": "viewer"},
    )
    assert duplicate.status_code == 409
    duplicate_email = client.post(
        "/api/v1/users",
        headers=headers,
        json={
            "username": "anotheruser",
            "email": "newoperator@example.com",
            "password": "StrongPass!2026",
            "role": "viewer",
        },
    )
    assert duplicate_email.status_code == 409

    listing = client.get("/api/v1/users", headers=headers)
    assert listing.status_code == 200
    assert listing.json()["total"] == 4
    fetched = client.get(f"/api/v1/users/{user_id}", headers=headers)
    assert fetched.status_code == 200

    updated = client.patch(
        f"/api/v1/users/{user_id}",
        headers=headers,
        json={"full_name": "Renamed Operator", "email": "renamed@example.com"},
    )
    assert updated.status_code == 200
    assert updated.json()["full_name"] == "Renamed Operator"

    assert login(client, "newoperator", "StrongPass!2026").status_code == 200


def test_role_change_requires_admin_password_and_blocks_self(client, seed_users):
    headers = _admin_headers(client)
    user_id = seed_users["operator"]["id"]
    missing = client.patch(
        f"/api/v1/users/{user_id}", headers=headers, json={"role": "viewer"}
    )
    assert missing.status_code == 403
    assert missing.json()["error"] == "reauthentication_required"
    wrong = client.patch(
        f"/api/v1/users/{user_id}",
        headers=headers,
        json={"role": "viewer", "current_password": "WrongPass!2026"},
    )
    assert wrong.status_code == 403
    ok = client.patch(
        f"/api/v1/users/{user_id}",
        headers=headers,
        json={"role": "viewer", "current_password": PASSWORD},
    )
    assert ok.status_code == 200
    assert ok.json()["role"] == "viewer"

    admin_id = seed_users["administrator"]["id"]
    self_role = client.patch(
        f"/api/v1/users/{admin_id}",
        headers=headers,
        json={"role": "viewer", "current_password": PASSWORD},
    )
    assert self_role.status_code == 403


def test_status_suspend_reactivate_disable_revokes_tokens(client, seed_users):
    headers = _admin_headers(client)
    operator_tokens = login(client, "operatoruser").json()
    user_id = seed_users["operator"]["id"]
    suspended = client.patch(
        f"/api/v1/users/{user_id}/status",
        headers=headers,
        json={"status": "suspended", "current_password": PASSWORD},
    )
    assert suspended.status_code == 200
    assert suspended.json()["status"] == "suspended"
    assert (
        client.get(
            "/api/v1/auth/me", headers=auth_headers(operator_tokens["access_token"])
        ).status_code
        == 401
    )
    assert login(client, "operatoruser").status_code == 401
    reactivated = client.patch(
        f"/api/v1/users/{user_id}/status",
        headers=headers,
        json={"status": "active", "current_password": PASSWORD},
    )
    assert reactivated.status_code == 200
    assert login(client, "operatoruser").status_code == 200
    disabled = client.patch(
        f"/api/v1/users/{user_id}/status",
        headers=headers,
        json={"status": "disabled", "current_password": PASSWORD},
    )
    assert disabled.status_code == 200
    assert login(client, "operatoruser").status_code == 401
    admin_id = seed_users["administrator"]["id"]
    self_disable = client.patch(
        f"/api/v1/users/{admin_id}/status",
        headers=headers,
        json={"status": "disabled", "current_password": PASSWORD},
    )
    assert self_disable.status_code == 403


def test_delete_user_anonymises_and_blocks_login(client, seed_users, db_factory):
    headers = _admin_headers(client)
    viewer_id = seed_users["viewer"]["id"]
    deleted = client.request(
        "DELETE",
        f"/api/v1/users/{viewer_id}",
        headers=headers,
        json={"current_password": PASSWORD},
    )
    assert deleted.status_code == 200
    assert login(client, "vieweruser").status_code == 401
    from app.models.user import User

    with db_factory() as session:
        user = session.get(User, viewer_id)
        assert user.status == "deleted"
        assert user.username == f"deleted_user_{viewer_id}"
        assert user.email is None
        assert user.full_name is None
    assert client.get(f"/api/v1/users/{viewer_id}", headers=headers).status_code == 404


def test_user_creation_validation_errors_are_safe(client, seed_users):
    headers = _admin_headers(client)
    weak = client.post(
        "/api/v1/users",
        headers=headers,
        json={"username": "weakuser", "password": "short", "role": "viewer"},
    )
    assert weak.status_code == 422
    assert weak.json()["error"] == "validation_error"
    assert "short" not in weak.text
    bad_role = client.post(
        "/api/v1/users",
        headers=headers,
        json={"username": "roleuser", "password": "StrongPass!2026", "role": "superuser"},
    )
    assert bad_role.status_code == 422
    missing = client.get("/api/v1/users/99999", headers=headers)
    assert missing.status_code == 404
    assert missing.json() == {"error": "not_found"}


def test_role_and_permission_management(client, seed_users):
    headers = _admin_headers(client)
    roles = client.get("/api/v1/roles", headers=headers)
    assert roles.status_code == 200
    names = {item["name"] for item in roles.json()["items"]}
    assert names == {"administrator", "operator", "viewer"}
    permissions = client.get("/api/v1/permissions", headers=headers)
    assert permissions.status_code == 200
    assert permissions.json()["total"] == 19

    roles_list = roles.json()["items"]
    viewer_role = next(item for item in roles_list if item["name"] == "viewer")
    role_perms = client.get(
        f"/api/v1/roles/{viewer_role['id']}/permissions", headers=headers
    )
    assert role_perms.status_code == 200
    assert set(role_perms.json()["permissions"]) == {
        "dashboard:view",
        "history:view",
        "advisory:view",
    }

    missing_password = client.put(
        f"/api/v1/roles/{viewer_role['id']}/permissions",
        headers=headers,
        json={"permissions": ["dashboard:view"]},
    )
    assert missing_password.status_code == 403
    updated = client.put(
        f"/api/v1/roles/{viewer_role['id']}/permissions",
        headers=headers,
        json={
            "permissions": ["dashboard:view", "history:view", "advisory:view", "alerts:manage"],
            "current_password": PASSWORD,
        },
    )
    assert updated.status_code == 200
    assert "alerts:manage" in updated.json()["permissions"]
    unknown = client.put(
        f"/api/v1/roles/{viewer_role['id']}/permissions",
        headers=headers,
        json={"permissions": ["not:a_permission"], "current_password": PASSWORD},
    )
    assert unknown.status_code == 422

    custom = client.post(
        "/api/v1/roles",
        headers=headers,
        json={"name": "superuser", "description": "Not allowed"},
    )
    assert custom.status_code == 403

    patched = client.patch(
        f"/api/v1/roles/{viewer_role['id']}",
        headers=headers,
        json={"description": "Updated viewer", "current_password": PASSWORD},
    )
    assert patched.status_code == 200
    assert patched.json()["description"] == "Updated viewer"
    system_deactivate = client.patch(
        f"/api/v1/roles/{viewer_role['id']}",
        headers=headers,
        json={"is_active": False, "current_password": PASSWORD},
    )
    assert system_deactivate.status_code == 422
