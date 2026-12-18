"""API tests for workflow features: customer details, corrections, assignment, close,
CSV export, reply email, audit log, and login rate limit."""
import pytest
from fastapi.testclient import TestClient

from src import api, auth, store
from src.config import ADMIN_EMAIL, ADMIN_PASSWORD

FAKE_RESULT = {
    "category": "shipping",
    "category_confidence": 0.9,
    "priority": "medium",
    "priority_confidence": 0.8,
    "reply": "Standard delivery takes 3 to 5 business days.",
    "sources": [{"title": "Shipping policy", "section": "Delivery times", "similarity": 0.8}],
    "top_similarity": 0.8,
    "grounding_overlap": 1.0,
    "status": "auto_replied",
    "escalation_reasons": [],
    "llm": "Ollama (qwen2.5:3b)",
}


@pytest.fixture(autouse=True)
def stub_rag(monkeypatch):
    monkeypatch.setattr(api.rag, "answer_ticket", lambda subject, body, order=None: dict(FAKE_RESULT))
    monkeypatch.setattr(api.llm, "is_available", lambda: True)


@pytest.fixture()
def client():
    store.create_user(ADMIN_EMAIL, "Admin", auth.hash_password(ADMIN_PASSWORD), role="admin")
    test_client = TestClient(api.app)
    resp = test_client.post(
        "/api/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    )
    assert resp.status_code == 200
    test_client.headers.update({"Authorization": f"Bearer {resp.json()['access_token']}"})
    return test_client


def create(client, **extra):
    payload = {"subject": "Where is my order?", "body": "My parcel is late."}
    payload.update(extra)
    return client.post("/api/tickets", json=payload)


def test_create_ticket_with_customer_details(client):
    resp = create(
        client,
        customer_name=" Asha Rao ",
        customer_email=" Asha@Example.com ",
        channel="email",
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["customer_name"] == "Asha Rao"
    assert body["customer_email"] == "asha@example.com"
    assert body["channel"] == "email"
    assert body["predicted_category"] == "shipping"
    assert body["predicted_priority"] == "medium"


def test_create_ticket_rejects_bad_customer_email(client):
    resp = create(client, customer_email="bad")
    assert resp.status_code == 422


def test_create_ticket_audit_entry(client):
    create(client)
    entries = client.get("/api/audit").json()
    assert entries[0]["action"] == "ticket.created"
    assert entries[0]["ticket_id"] == 1
    assert entries[0]["user_email"] == ADMIN_EMAIL


def test_approve_sends_email_when_configured(client, monkeypatch):
    sent = []

    def fake_send(to_email, subject, body):
        sent.append((to_email, subject, body))
        return True

    monkeypatch.setattr(api.mailer, "is_configured", lambda: True)
    monkeypatch.setattr(api.mailer, "send_reply", fake_send)
    created = create(client, customer_email="asha@example.com").json()
    resp = client.post(
        f"/api/tickets/{created['id']}/approve",
        json={"edited_reply": "Your parcel arrives soon."},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["email_sent"] is True
    assert body["reply_sent_at"] is not None
    assert sent == [("asha@example.com", "Where is my order?", "Your parcel arrives soon.")]
    assert "email_error" not in body


def test_approve_reports_email_not_configured(client, monkeypatch):
    monkeypatch.setattr(api.mailer, "is_configured", lambda: False)
    created = create(client, customer_email="asha@example.com").json()
    body = client.post(f"/api/tickets/{created['id']}/approve").json()
    assert body["email_sent"] is False
    assert "SMTP" in body["email_error"]
    assert body["reply_sent_at"] is None


def test_approve_reports_email_failure(client, monkeypatch):
    def broken(to_email, subject, body):
        raise api.mailer.MailError("mailbox down")

    monkeypatch.setattr(api.mailer, "is_configured", lambda: True)
    monkeypatch.setattr(api.mailer, "send_reply", broken)
    created = create(client, customer_email="asha@example.com").json()
    body = client.post(f"/api/tickets/{created['id']}/approve").json()
    assert body["status"] == "approved"
    assert body["email_sent"] is False
    assert "mailbox down" in body["email_error"]


def test_approve_without_customer_email_skips_email(client, monkeypatch):
    monkeypatch.setattr(api.mailer, "is_configured", lambda: True)
    created = create(client).json()
    body = client.post(f"/api/tickets/{created['id']}/approve").json()
    assert body["email_sent"] is False
    assert "email_error" not in body


def test_correct_ticket(client):
    created = create(client).json()
    resp = client.post(
        f"/api/tickets/{created['id']}/correct",
        json={"category": "billing", "priority": "urgent"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["category"] == "billing"
    assert body["corrected_category"] == "billing"
    assert body["priority"] == "urgent"
    assert body["corrected_priority"] == "urgent"
    assert body["predicted_category"] == "shipping"
    assert body["predicted_priority"] == "medium"
    assert client.post("/api/tickets/9999/correct", json={"category": "billing"}).status_code == 404
    assert (
        client.post(f"/api/tickets/{created['id']}/correct", json={"category": "nope"}).status_code
        == 422
    )
    assert (
        client.post(f"/api/tickets/{created['id']}/correct", json={"priority": "nope"}).status_code
        == 422
    )
    assert client.post(f"/api/tickets/{created['id']}/correct", json={}).status_code == 422


def test_assign_ticket(client):
    store.create_user("agent@test.local", "Agent", auth.hash_password("agent-pass-1"), role="agent")
    store.create_user("off@test.local", "Off", auth.hash_password("agent-pass-1"))
    store.update_user(store.get_user_with_hash("off@test.local")["id"], is_active=False)
    ticket_id = create(client).json()["id"]

    me = client.post(f"/api/tickets/{ticket_id}/assign").json()
    assert me["assigned_to"] == ADMIN_EMAIL

    other = client.post(f"/api/tickets/{ticket_id}/assign", json={"email": "agent@test.local"}).json()
    assert other["assigned_to"] == "agent@test.local"

    missing = client.post(f"/api/tickets/{ticket_id}/assign", json={"email": "nobody@test.local"})
    assert missing.status_code == 404
    inactive = client.post(f"/api/tickets/{ticket_id}/assign", json={"email": "off@test.local"})
    assert inactive.status_code == 404

    unassigned = client.post(f"/api/tickets/{ticket_id}/assign", json={"unassign": True}).json()
    assert unassigned["assigned_to"] is None
    assert client.post("/api/tickets/9999/assign").status_code == 404


def test_list_tickets_filter_by_assignee(client):
    store.create_user("agent@test.local", "Agent", auth.hash_password("agent-pass-1"), role="agent")
    first = create(client).json()
    create(client, subject="Second ticket", body="Body two.")
    client.post(f"/api/tickets/{first['id']}/assign", json={"email": "agent@test.local"})
    mine = client.get("/api/tickets", params={"assigned_to": "agent@test.local"}).json()
    assert mine["total"] == 1
    assert mine["items"][0]["id"] == first["id"]


def test_close_ticket(client):
    created = create(client).json()
    resp = client.post(f"/api/tickets/{created['id']}/close")
    assert resp.status_code == 200
    assert resp.json()["status"] == "closed"
    assert resp.json()["reviewed_by"] == ADMIN_EMAIL
    closed = client.get("/api/tickets?status=closed").json()
    assert closed["total"] == 1
    assert closed["items"][0]["status"] == "closed"
    assert client.post("/api/tickets/9999/close").status_code == 404


def test_export_tickets_csv(client):
    create(client, subject="CSV export test", customer_email="a@b.com")
    resp = client.get("/api/tickets/export.csv")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/csv")
    assert "attachment" in resp.headers["content-disposition"]
    lines = resp.text.strip().splitlines()
    assert lines[0].startswith("id,created_at,status,category")
    assert "CSV export test" in resp.text
    assert "a@b.com" in resp.text


def test_export_requires_login():
    client = TestClient(api.app)
    assert client.get("/api/tickets/export.csv").status_code == 401


def test_audit_requires_admin():
    agent = store.create_user("agent@test.local", "Agent", auth.hash_password("agent-pass-1"), role="agent")
    client = TestClient(api.app)
    resp = client.get("/api/audit", headers={"Authorization": f"Bearer {auth.create_token(agent)}"})
    assert resp.status_code == 403


def test_login_rate_limit(client):
    # A fresh failed-attempt window for this email and test client.
    api.login_limiter.reset()
    for _ in range(api.login_limiter.max_attempts):
        resp = client.post("/api/auth/login", json={"email": ADMIN_EMAIL, "password": "wrong"})
        assert resp.status_code == 401
    blocked = client.post(
        "/api/auth/login", json={"email": ADMIN_EMAIL, "password": "wrong"}
    )
    assert blocked.status_code == 429
    assert "Too many login attempts" in blocked.json()["detail"]
    api.login_limiter.reset()


def test_analytics_edit_rate_and_corrections(client):
    first = create(client, subject="One", body="Body one.").json()
    second = create(client, subject="Two", body="Body two.").json()
    client.post(f"/api/tickets/{first['id']}/correct", json={"category": "billing"})
    client.post(f"/api/tickets/{second['id']}/correct", json={"priority": "urgent"})
    client.post(
        f"/api/tickets/{first['id']}/approve", json={"edited_reply": "Edited text for the customer."}
    )
    client.post(f"/api/tickets/{second['id']}/approve")
    body = client.get("/api/analytics").json()
    assert body["edit_rate"] == 0.5
    assert body["corrections"] == {
        "corrected_category": 1,
        "corrected_priority": 1,
        "category_accuracy": 0.0,
        "priority_accuracy": 0.0,
    }
