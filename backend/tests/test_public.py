"""Tests for the public customer form, AI reply flow, order verification, and admin escalation."""
import pytest
from fastapi.testclient import TestClient

from src import api, auth, rag, store
from src.config import ADMIN_EMAIL, ADMIN_PASSWORD

# The real RAG function, saved before the autouse fixture replaces it.
REAL_ANSWER_TICKET = rag.answer_ticket

FAKE_PREDICTION = {
    "category": "shipping",
    "category_confidence": 0.9,
    "category_probabilities": {"shipping": 0.9},
    "priority": "medium",
    "priority_confidence": 0.8,
    "priority_probabilities": {"medium": 0.8},
}

ORDER = {
    "order_id": "BC-1001",
    "customer_email": "asha.rao@example.com",
    "customer_name": "Asha Rao",
    "status": "delivered",
    "items": "Wireless Mouse x1",
    "total": "34.97",
    "placed_at": "2026-12-01",
    "shipped_at": "2026-12-02",
    "delivered_at": "2026-12-05",
}

PAYLOAD = {
    "subject": "Where is my order?",
    "body": "My order has not arrived.",
    "customer_name": "Asha Rao",
    "customer_email": "asha.rao@example.com",
    "order_id": "bc-1001",
}

CALLS = []


@pytest.fixture(autouse=True)
def stub_ai(monkeypatch):
    CALLS.clear()
    monkeypatch.setattr(api.classifier, "predict", lambda subject, body: dict(FAKE_PREDICTION))

    def fake_answer(subject, body, order=None):
        CALLS.append({"subject": subject, "body": body, "order": order})
        if order:
            reply = f"Order {order['order_id']} was {order.get('status')}. You can return it within 30 days."
        else:
            reply = "Here is the policy answer for your question."
        return {
            "category": "shipping",
            "category_confidence": 0.9,
            "priority": "medium",
            "priority_confidence": 0.8,
            "reply": reply,
            "sources": [{"title": "Shipping policy", "section": "Tracking", "similarity": 0.8}],
            "top_similarity": 0.8,
            "escalation_reasons": [],
            "status": "auto_replied",
            "llm": "Ollama (qwen2.5:3b)",
        }

    monkeypatch.setattr(api.rag, "answer_ticket", fake_answer)
    store.upsert_order(ORDER)


@pytest.fixture()
def public_client():
    return TestClient(api.app)


@pytest.fixture()
def admin_client():
    store.create_user(ADMIN_EMAIL, "Admin", auth.hash_password(ADMIN_PASSWORD), role="admin")
    client = TestClient(api.app)
    resp = client.post("/api/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    assert resp.status_code == 200
    client.headers.update({"Authorization": f"Bearer {resp.json()['access_token']}"})
    return client


@pytest.fixture()
def agent_client():
    email = "agent@test.local"
    store.create_user(email, "Agent", auth.hash_password("agent-pass-123"), role="agent")
    client = TestClient(api.app)
    resp = client.post("/api/auth/login", json={"email": email, "password": "agent-pass-123"})
    assert resp.status_code == 200
    client.headers.update({"Authorization": f"Bearer {resp.json()['access_token']}"})
    return client


def test_public_form_gets_ai_draft_with_verified_order(public_client):
    resp = public_client.post("/api/public/tickets", json=PAYLOAD)
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "received"
    assert body["order_verified"] is True
    # The form answers at once; the AI runs in the background.
    assert body["ticket_status"] == "processing"

    ticket = store.get_ticket(body["id"])
    # The background task wrote the draft. A human still must approve it.
    assert ticket["status"] == "auto_replied"
    assert ticket["reply"] == "Order BC-1001 was delivered. You can return it within 30 days."
    assert ticket["sources"][0]["title"] == "Shipping policy"
    assert ticket["assigned_to"] is None
    assert ticket["reviewed_by"] is None
    assert ticket["escalation_reasons"] == []
    assert ticket["customer_email"] == "asha.rao@example.com"
    assert ticket["channel"] == "web"
    assert ticket["category"] == "shipping"
    assert ticket["predicted_category"] == "shipping"
    assert ticket["order_id"] == "BC-1001"
    assert ticket["order_verified"] is True
    assert ticket["order"]["status"] == "delivered"
    assert ticket["order"]["items"] == "Wireless Mouse x1"
    assert "customer_email" not in ticket["order"]
    # The AI got the verified order facts, without the customer email.
    assert CALLS[0]["order"]["order_id"] == "BC-1001"
    assert CALLS[0]["order"]["status"] == "delivered"
    assert "customer_email" not in CALLS[0]["order"]

    entries = store.list_audit()
    actions = {e["action"]: e for e in entries}
    assert actions["ticket.submitted"]["user_email"] == "public-form"
    assert actions["ticket.processed"]["user_email"] == "ai-worker"


def test_public_ticket_without_order_still_gets_ai_answer(public_client):
    payload = {k: v for k, v in PAYLOAD.items() if k != "order_id"}
    body = public_client.post("/api/public/tickets", json=payload).json()
    assert body["order_verified"] is False
    ticket = store.get_ticket(body["id"])
    assert ticket["order_id"] is None
    assert ticket["order_verified"] is False
    assert ticket["status"] == "auto_replied"
    assert ticket["reply"] == "Here is the policy answer for your question."
    assert CALLS[0]["order"] is None


def test_public_ticket_goes_to_human_when_guard_fails(public_client, monkeypatch):
    def low_confidence(subject, body, order=None):
        return {
            "category": "shipping",
            "category_confidence": 0.2,
            "priority": "medium",
            "priority_confidence": 0.7,
            "reply": "We are checking your case.",
            "sources": [],
            "top_similarity": 0.2,
            "escalation_reasons": ["low category confidence (0.2)"],
            "status": "needs_human",
            "llm": "Ollama (qwen2.5:3b)",
        }

    monkeypatch.setattr(api.rag, "answer_ticket", low_confidence)
    body = public_client.post("/api/public/tickets", json=PAYLOAD).json()
    assert body["ticket_status"] == "processing"
    ticket = store.get_ticket(body["id"])
    assert ticket["status"] == "needs_human"
    assert ticket["reply"] == "We are checking your case."
    assert ticket["escalation_reasons"] == ["low category confidence (0.2)"]


def test_public_ticket_moves_to_human_when_ai_processing_fails(public_client, monkeypatch):
    def broken(subject, body, order=None):
        raise RuntimeError("LLM crashed")

    monkeypatch.setattr(api.rag, "answer_ticket", broken)
    body = public_client.post("/api/public/tickets", json=PAYLOAD).json()
    ticket = store.get_ticket(body["id"])
    assert ticket["status"] == "needs_human"
    assert ticket["reply"] is None
    assert "AI processing failed" in ticket["escalation_reasons"][0]
    actions = [e["action"] for e in store.list_audit()]
    assert "ticket.processed" not in actions


def test_restart_returns_processing_tickets_to_human():
    result = {
        "category": "shipping",
        "category_confidence": 0.9,
        "priority": "medium",
        "priority_confidence": 0.8,
        "reply": None,
        "status": "processing",
        "sources": [],
        "escalation_reasons": [],
        "top_similarity": None,
    }
    saved = store.create_ticket("Still working?", "No reply yet.", result)
    assert saved["status"] == "processing"
    assert store.reset_processing_tickets() == 1
    ticket = store.get_ticket(saved["id"])
    assert ticket["status"] == "needs_human"
    assert "server restart" in ticket["escalation_reasons"][0]
    # Running again does nothing.
    assert store.reset_processing_tickets() == 0


def test_wrong_email_does_not_verify_order_and_skips_ai_draft(public_client):
    payload = dict(PAYLOAD, customer_email="other@example.com")
    body = public_client.post("/api/public/tickets", json=payload).json()
    assert body["order_verified"] is False
    assert body["ticket_status"] == "needs_human"
    ticket = store.get_ticket(body["id"])
    assert ticket["order_id"] == "BC-1001"
    assert ticket["order_verified"] is False
    assert ticket["order"] is None
    assert ticket["reply"] is None
    assert ticket["status"] == "needs_human"
    assert ticket["escalation_reasons"] == ["order not verified"]
    assert CALLS == []


def test_unknown_order_is_not_verified(public_client):
    payload = dict(PAYLOAD, order_id="BC-9999")
    body = public_client.post("/api/public/tickets", json=payload).json()
    assert body["order_verified"] is False
    ticket = store.get_ticket(body["id"])
    assert ticket["order"] is None
    assert ticket["reply"] is None
    assert ticket["escalation_reasons"] == ["order not verified"]
    assert CALLS == []


def test_public_form_rejects_bad_email(public_client):
    payload = dict(PAYLOAD, customer_email="bad")
    assert public_client.post("/api/public/tickets", json=payload).status_code == 422


def test_public_form_honeypot_drops_ticket(public_client):
    payload = dict(PAYLOAD, website="http://spam.example")
    resp = public_client.post("/api/public/tickets", json=payload)
    assert resp.status_code == 200
    assert resp.json()["id"] is None
    assert store.count_tickets() == 0


def test_public_form_rate_limit(public_client):
    statuses = [public_client.post("/api/public/tickets", json=PAYLOAD).status_code for _ in range(6)]
    assert statuses[:5] == [200] * 5
    assert statuses[5] == 429


def test_agent_ticket_verifies_order_and_uses_facts(agent_client):
    resp = agent_client.post(
        "/api/tickets",
        json={
            "subject": "Where is my order?",
            "body": "My order has not arrived.",
            "customer_email": "asha.rao@example.com",
            "order_id": "bc-1001",
        },
    )
    assert resp.status_code == 200
    ticket = resp.json()
    assert ticket["order_verified"] is True
    assert ticket["order_id"] == "BC-1001"
    assert ticket["order"]["status"] == "delivered"
    assert "BC-1001" in ticket["reply"]
    assert CALLS[0]["order"]["status"] == "delivered"


def test_agent_ticket_with_unverified_order_needs_human(agent_client):
    resp = agent_client.post(
        "/api/tickets",
        json={
            "subject": "Where is my order?",
            "body": "My order has not arrived.",
            "customer_email": "other@example.com",
            "order_id": "BC-1001",
        },
    )
    ticket = resp.json()
    assert ticket["order_verified"] is False
    assert ticket["order"] is None
    assert ticket["status"] == "needs_human"
    assert "order not verified" in ticket["escalation_reasons"]
    assert CALLS[0]["order"] is None


def test_draft_endpoint_requires_login(public_client):
    assert public_client.post("/api/tickets/1/draft").status_code == 401


def test_draft_endpoint_uses_verified_order(agent_client, monkeypatch):
    calls = []

    def fake_answer(subject, body, order=None):
        calls.append({"subject": subject, "body": body, "order": order})
        return {
            "category": "shipping",
            "category_confidence": 0.8,
            "priority": "medium",
            "priority_confidence": 0.7,
            "reply": "Your order BC-1001 was delivered on 2026-12-05.",
            "sources": [{"title": "Shipping policy", "section": "Tracking", "similarity": 0.8}],
            "top_similarity": 0.8,
            "escalation_reasons": [],
            "status": "auto_replied",
            "llm": "Ollama (qwen2.5:3b)",
        }

    monkeypatch.setattr(api.rag, "answer_ticket", fake_answer)
    public = TestClient(api.app).post("/api/public/tickets", json=PAYLOAD).json()
    resp = agent_client.post(f"/api/tickets/{public['id']}/draft")
    assert resp.status_code == 200
    body = resp.json()
    assert body["reply"] == "Your order BC-1001 was delivered on 2026-12-05."
    assert body["status"] == "auto_replied"
    assert body["sources"][0]["title"] == "Shipping policy"
    # Once on submit, once when the agent asks again.
    assert len(calls) == 2
    assert calls[-1]["order"]["order_id"] == "BC-1001"
    assert calls[-1]["order"]["status"] == "delivered"
    assert "customer_email" not in calls[-1]["order"]
    assert store.list_audit()[0]["action"] == "ticket.drafted"


def test_draft_endpoint_skips_order_when_not_verified(agent_client, monkeypatch):
    calls = []

    def fake_answer(subject, body, order=None):
        calls.append(order)
        return {
            "category": "shipping",
            "category_confidence": 0.8,
            "priority": "medium",
            "priority_confidence": 0.7,
            "reply": "We are checking your case.",
            "sources": [],
            "top_similarity": 0.5,
            "escalation_reasons": ["low retrieval similarity (0.5)"],
            "status": "needs_human",
            "llm": "Ollama (qwen2.5:3b)",
        }

    monkeypatch.setattr(api.rag, "answer_ticket", fake_answer)
    payload = dict(PAYLOAD, customer_email="other@example.com")
    public = TestClient(api.app).post("/api/public/tickets", json=payload).json()
    body = agent_client.post(f"/api/tickets/{public['id']}/draft").json()
    assert calls == [None]
    assert body["escalation_reasons"] == ["low retrieval similarity (0.5)"]


def test_draft_endpoint_errors(agent_client, monkeypatch):
    assert agent_client.post("/api/tickets/9999/draft").status_code == 404
    public = TestClient(api.app).post("/api/public/tickets", json=PAYLOAD).json()
    agent_client.post(f"/api/tickets/{public['id']}/approve", json={"edited_reply": "Done."})
    assert agent_client.post(f"/api/tickets/{public['id']}/draft").status_code == 409


def test_agent_escalates_to_admin_and_admin_clears(agent_client, admin_client):
    public = TestClient(api.app).post("/api/public/tickets", json=PAYLOAD).json()
    ticket_id = public["id"]

    # A normal ticket is not in the admin queue.
    analytics = admin_client.get("/api/analytics").json()
    assert analytics["escalated_to_admin"] == 0

    resp = agent_client.post(f"/api/tickets/{ticket_id}/escalate-admin")
    assert resp.status_code == 200
    assert resp.json()["escalated_to_admin"] is True
    assert resp.json()["status"] == "needs_human"

    queue = admin_client.get("/api/tickets", params={"escalated": "true"}).json()
    assert [t["id"] for t in queue["items"]] == [ticket_id]
    assert admin_client.get("/api/analytics").json()["escalated_to_admin"] == 1

    # Only an admin can clear an escalation.
    assert agent_client.post(f"/api/tickets/{ticket_id}/clear-escalation").status_code == 403
    cleared = admin_client.post(f"/api/tickets/{ticket_id}/clear-escalation").json()
    assert cleared["escalated_to_admin"] is False
    assert admin_client.get("/api/tickets", params={"escalated": "true"}).json()["items"] == []

    actions = [e["action"] for e in store.list_audit()]
    assert "ticket.escalated_admin" in actions
    assert "ticket.escalation_cleared" in actions


def test_approve_and_close_resolve_admin_escalation(agent_client, admin_client):
    first = TestClient(api.app).post("/api/public/tickets", json=PAYLOAD).json()["id"]
    second = TestClient(api.app).post("/api/public/tickets", json=PAYLOAD).json()["id"]
    agent_client.post(f"/api/tickets/{first}/escalate-admin")
    agent_client.post(f"/api/tickets/{second}/escalate-admin")

    approved = admin_client.post(f"/api/tickets/{first}/approve", json={}).json()
    assert approved["escalated_to_admin"] is False
    closed = admin_client.post(f"/api/tickets/{second}/close").json()
    assert closed["escalated_to_admin"] is False
    assert admin_client.get("/api/tickets", params={"escalated": "true"}).json()["items"] == []


def test_escalate_admin_errors(agent_client):
    assert agent_client.post("/api/tickets/9999/escalate-admin").status_code == 404
    public = TestClient(api.app).post("/api/public/tickets", json=PAYLOAD).json()
    agent_client.post(f"/api/tickets/{public['id']}/approve", json={})
    assert agent_client.post(f"/api/tickets/{public['id']}/escalate-admin").status_code == 409


def test_answer_ticket_puts_order_facts_in_prompt(monkeypatch):
    monkeypatch.setattr(
        rag.classifier,
        "predict",
        lambda subject, body: {
            "category": "shipping",
            "category_confidence": 0.9,
            "category_probabilities": {},
            "priority": "medium",
            "priority_confidence": 0.8,
            "priority_probabilities": {},
        },
    )
    monkeypatch.setattr(
        rag.vector_store,
        "search",
        lambda query, k=4: [
            {
                "title": "Shipping policy",
                "section": "Delivered orders",
                "similarity": 0.8,
                "text": "Delivered orders can be returned within 30 days with the order number.",
            }
        ],
    )
    prompts = []

    def fake_chat(messages):
        prompts.append(messages[1]["content"])
        return "Order BC-1001 was delivered on 2026-12-05. You can return it within 30 days with the order number."

    monkeypatch.setattr(rag.llm, "chat", fake_chat)
    monkeypatch.setattr(api.rag, "answer_ticket", REAL_ANSWER_TICKET)
    order = store.check_order("BC-1001", "asha.rao@example.com")["order"]
    result = rag.answer_ticket("Where is my order?", "My order has not arrived.", order=order)
    assert "Verified order record" in prompts[0]
    assert "Order: BC-1001" in prompts[0]
    assert "Status: delivered" in prompts[0]
    assert "asha.rao@example.com" not in prompts[0]
    assert result["status"] == "auto_replied"
    assert result["escalation_reasons"] == []


def test_check_order_and_csv_roundtrip(tmp_path):
    csv_path = tmp_path / "orders.csv"
    csv_path.write_text(
        "order_id,customer_email,status,items,total,placed_at\n"
        "bc-2001,Test@Example.com,paid,Keyboard x1,49.99,2026-12-01\n",
        encoding="utf-8",
    )
    assert store.load_orders_csv(csv_path) == 1
    assert store.check_order("BC-2001", "test@example.com")["verified"] is True
    assert store.check_order("bc-2001", "wrong@example.com")["verified"] is False
    assert store.check_order("BC-2001", "test@example.com")["order"]["items"] == "Keyboard x1"
    assert store.load_orders_csv(tmp_path / "missing.csv") == 0
