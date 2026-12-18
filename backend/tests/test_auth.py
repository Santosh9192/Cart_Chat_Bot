"""Tests for password hashing, tokens, user management, and login endpoints."""
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from src import api, auth, store


def make_user(email="agent@test.local", password="agent-pass-1", role="agent", active=True):
    user = store.create_user(email, "Test User", auth.hash_password(password), role=role)
    if not active:
        store.update_user(user["id"], is_active=False)
    return user


# ---------------------------------------------------------------------------
# Hashing and tokens
# ---------------------------------------------------------------------------

def test_hash_and_verify_password():
    stored = auth.hash_password("correct horse")
    assert stored.startswith("pbkdf2_sha256$")
    assert "correct horse" not in stored
    assert auth.verify_password("correct horse", stored) is True
    assert auth.verify_password("wrong horse", stored) is False


def test_verify_password_rejects_bad_hash():
    assert auth.verify_password("x", "plain-text") is False
    assert auth.verify_password("x", "") is False


def test_validate_email_and_password():
    assert auth.validate_email("  User@Test.LOCAL ") == "user@test.local"
    with pytest.raises(ValueError):
        auth.validate_email("not-an-email")
    assert auth.validate_password("long-enough") == "long-enough"
    with pytest.raises(ValueError):
        auth.validate_password("short")


def test_token_roundtrip_and_bad_token():
    user = {"id": 7, "email": "a@test.local", "role": "agent"}
    token = auth.create_token(user)
    payload = auth.decode_token(token)
    assert payload["sub"] == "7"
    assert payload["email"] == "a@test.local"
    assert payload["role"] == "agent"
    with pytest.raises(HTTPException) as err:
        auth.decode_token(token + "broken")
    assert err.value.status_code == 401


def test_authenticate():
    make_user(email="a@test.local", password="agent-pass-1")
    user = auth.authenticate("A@Test.local", "agent-pass-1")
    assert user["email"] == "a@test.local"
    assert "password_hash" not in user
    assert auth.authenticate("a@test.local", "wrong") is None
    assert auth.authenticate("missing@test.local", "agent-pass-1") is None


def test_authenticate_inactive_user():
    make_user(email="off@test.local", password="agent-pass-1", active=False)
    assert auth.authenticate("off@test.local", "agent-pass-1") is None


def test_bootstrap_admin_uses_env_password():
    created = auth.bootstrap_admin()
    assert created["email"] == auth.ADMIN_EMAIL
    assert created["role"] == "admin"
    assert auth.authenticate(auth.ADMIN_EMAIL, auth.ADMIN_PASSWORD) is not None
    assert auth.bootstrap_admin() is None


def test_bootstrap_admin_generates_password(monkeypatch, caplog):
    monkeypatch.setattr(auth, "ADMIN_PASSWORD", "")
    monkeypatch.setattr(auth, "ADMIN_EMAIL", "first@test.local")
    created = auth.bootstrap_admin()
    assert created["email"] == "first@test.local"
    assert store.count_users() == 1
    assert "generated password" in caplog.text


# ---------------------------------------------------------------------------
# API endpoints
# ---------------------------------------------------------------------------

def test_health_is_public(monkeypatch):
    monkeypatch.setattr(api.llm, "is_available", lambda: False)
    client = TestClient(api.app)
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_tickets_require_login():
    client = TestClient(api.app)
    assert client.get("/api/tickets").status_code == 401
    assert client.post("/api/tickets", json={"subject": "Hi", "body": "Body"}).status_code == 401
    assert (
        client.get("/api/tickets", headers={"Authorization": "Bearer bad-token"}).status_code
        == 401
    )


def test_login_and_me():
    make_user(email="a@test.local", password="agent-pass-1")
    client = TestClient(api.app)
    resp = client.post("/api/auth/login", json={"email": "a@test.local", "password": "agent-pass-1"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["email"] == "a@test.local"
    assert "password_hash" not in body["user"]
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.status_code == 200
    assert me.json()["email"] == "a@test.local"


def test_login_wrong_password_returns_401():
    make_user(email="a@test.local", password="agent-pass-1")
    client = TestClient(api.app)
    resp = client.post("/api/auth/login", json={"email": "a@test.local", "password": "nope"})
    assert resp.status_code == 401


def test_token_for_deactivated_user_is_rejected():
    user = make_user(email="a@test.local", password="agent-pass-1")
    token = auth.create_token(user)
    store.update_user(user["id"], is_active=False)
    client = TestClient(api.app)
    resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 401


def test_admin_can_manage_users():
    admin = make_user(email="admin@test.local", password="admin-pass-1", role="admin")
    client = TestClient(api.app)
    headers = {"Authorization": f"Bearer {auth.create_token(admin)}"}

    created = client.post(
        "/api/users",
        headers=headers,
        json={"email": "New@Test.local", "name": "New Agent", "password": "agent-pass-1"},
    )
    assert created.status_code == 200
    assert created.json()["email"] == "new@test.local"
    assert created.json()["role"] == "agent"
    assert "password_hash" not in created.json()

    duplicate = client.post(
        "/api/users",
        headers=headers,
        json={"email": "new@test.local", "name": "Again", "password": "agent-pass-1"},
    )
    assert duplicate.status_code == 409

    bad_email = client.post(
        "/api/users",
        headers=headers,
        json={"email": "bad", "name": "Bad", "password": "agent-pass-1"},
    )
    assert bad_email.status_code == 422

    users = client.get("/api/users", headers=headers)
    assert users.status_code == 200
    assert {u["email"] for u in users.json()} == {"admin@test.local", "new@test.local"}

    new_id = created.json()["id"]
    reset = client.patch(
        f"/api/users/{new_id}", headers=headers, json={"password": "brand-new-pass"}
    )
    assert reset.status_code == 200
    assert auth.authenticate("new@test.local", "brand-new-pass") is not None

    updated = client.patch(
        f"/api/users/{new_id}", headers=headers, json={"is_active": False, "name": "Off"}
    )
    assert updated.status_code == 200
    assert updated.json()["is_active"] is False
    assert updated.json()["name"] == "Off"

    missing = client.patch("/api/users/9999", headers=headers, json={"name": "X"})
    assert missing.status_code == 404


def test_admin_cannot_deactivate_or_demote_self():
    admin = make_user(email="admin@test.local", password="admin-pass-1", role="admin")
    client = TestClient(api.app)
    headers = {"Authorization": f"Bearer {auth.create_token(admin)}"}
    resp = client.patch(f"/api/users/{admin['id']}", headers=headers, json={"is_active": False})
    assert resp.status_code == 400
    resp = client.patch(f"/api/users/{admin['id']}", headers=headers, json={"role": "agent"})
    assert resp.status_code == 400


def test_agent_cannot_manage_users():
    agent = make_user(email="agent@test.local", password="agent-pass-1", role="agent")
    client = TestClient(api.app)
    headers = {"Authorization": f"Bearer {auth.create_token(agent)}"}
    assert client.get("/api/users", headers=headers).status_code == 403
    resp = client.post(
        "/api/users",
        headers=headers,
        json={"email": "x@test.local", "name": "X", "password": "agent-pass-1"},
    )
    assert resp.status_code == 403
