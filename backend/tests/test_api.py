"""API tests with FastAPI TestClient. The RAG pipeline is replaced by a stub."""
import pytest
from fastapi.testclient import TestClient

from src import api, auth, llm, store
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


def test_health(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["llm"] == llm.active_provider()
    assert body["llm_available"] is True


def test_create_ticket(client):
    resp = client.post(
        "/api/tickets",
        json={"subject": "Where is my order?", "body": "My parcel is late."},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["id"] == 1
    assert body["category"] == "shipping"
    assert body["status"] == "auto_replied"
    assert body["llm"] == "Ollama (qwen2.5:3b)"
    assert body["escalation_reasons"] == []
    assert store.get_ticket(1) is not None


def test_create_ticket_validation_error(client):
    resp = client.post("/api/tickets", json={"subject": "A", "body": "short"})
    assert resp.status_code == 422


def test_get_ticket_and_404(client):
    created = client.post(
        "/api/tickets",
        json={"subject": "Where is my order?", "body": "My parcel is late."},
    ).json()
    assert client.get(f"/api/tickets/{created['id']}").status_code == 200
    assert client.get("/api/tickets/9999").status_code == 404


def test_list_tickets_and_filter(client):
    client.post("/api/tickets", json={"subject": "First", "body": "Body one."})
    client.post("/api/tickets", json={"subject": "Second", "body": "Body two."})
    resp = client.get("/api/tickets")
    assert resp.status_code == 200
    body = resp.json()
    assert [t["subject"] for t in body["items"]] == ["Second", "First"]
    assert body["total"] == 2
    assert body["limit"] == store.DEFAULT_PAGE_SIZE
    assert body["offset"] == 0

    filtered = client.get("/api/tickets?status=auto_replied").json()
    assert filtered["total"] == 2
    assert filtered["items"] == body["items"]

    approved = client.get("/api/tickets?status=approved").json()
    assert approved["items"] == []
    assert approved["total"] == 0


def test_list_tickets_search_and_paging(client):
    for i in range(5):
        client.post("/api/tickets", json={"subject": f"Order {i}", "body": f"Message about refund {i}."})
    client.post("/api/tickets", json={"subject": "Shipping question", "body": "Where is my parcel?"})

    found = client.get("/api/tickets?q=refund").json()
    assert found["total"] == 5
    assert all("refund" in t["body"] for t in found["items"])

    found_subject = client.get("/api/tickets?q=Shipping").json()
    assert found_subject["total"] == 1

    page = client.get("/api/tickets?limit=2&offset=2").json()
    assert page["total"] == 6
    assert len(page["items"]) == 2
    assert [t["id"] for t in page["items"]] == [4, 3]

    assert client.get("/api/tickets?limit=0").status_code == 422
    assert client.get("/api/tickets?limit=500").status_code == 422


def test_list_tickets_category_filter(client):
    client.post("/api/tickets", json={"subject": "First", "body": "Body one."})
    assert client.get("/api/tickets?category=shipping").json()["total"] == 1
    assert client.get("/api/tickets?category=billing").json()["total"] == 0


def test_approve_with_edit_and_404(client):
    created = client.post(
        "/api/tickets",
        json={"subject": "Where is my order?", "body": "My parcel is late."},
    ).json()
    resp = client.post(
        f"/api/tickets/{created['id']}/approve",
        json={"edited_reply": "Your parcel arrives in 3 to 5 business days."},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "approved"
    assert body["edited_reply"] == "Your parcel arrives in 3 to 5 business days."
    assert body["reviewed_by"] == ADMIN_EMAIL
    assert body["reviewed_at"] is not None
    assert client.post("/api/tickets/9999/approve").status_code == 404


def test_approve_ignores_blank_edit(client):
    created = client.post(
        "/api/tickets",
        json={"subject": "Where is my order?", "body": "My parcel is late."},
    ).json()
    resp = client.post(f"/api/tickets/{created['id']}/approve", json={"edited_reply": "   "})
    assert resp.status_code == 200
    assert resp.json()["edited_reply"] is None


def test_escalate_and_404(client):
    created = client.post(
        "/api/tickets",
        json={"subject": "Where is my order?", "body": "My parcel is late."},
    ).json()
    resp = client.post(f"/api/tickets/{created['id']}/escalate")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "needs_human"
    assert body["reviewed_by"] == ADMIN_EMAIL
    assert client.post("/api/tickets/9999/escalate").status_code == 404


def test_ask_docs(client, monkeypatch):
    monkeypatch.setattr(
        api.rag,
        "ask_docs",
        lambda question: {"question": question, "answer": "Answer", "sources": [], "top_similarity": 0.5},
    )
    resp = client.post("/api/ask", json={"question": "What is the refund time?"})
    assert resp.status_code == 200
    assert resp.json()["answer"] == "Answer"


def test_ask_docs_llm_down_returns_503(client, monkeypatch):
    def fail(question):
        raise llm.LLMError("server down")

    monkeypatch.setattr(api.rag, "ask_docs", fail)
    resp = client.post("/api/ask", json={"question": "What is the refund time?"})
    assert resp.status_code == 503
    assert "server down" in resp.json()["detail"]


def test_stats(client):
    client.post("/api/tickets", json={"subject": "First", "body": "Body one."})
    client.post("/api/tickets", json={"subject": "Second", "body": "Body two."})
    client.post("/api/tickets/1/approve")
    resp = client.get("/api/stats")
    assert resp.status_code == 200
    assert resp.json() == {
        "total": 2,
        "by_status": {"approved": 1, "auto_replied": 1},
        "auto_reply_rate": 0.5,
    }


def test_analytics(client):
    client.post("/api/tickets", json={"subject": "First", "body": "Body one."})
    client.post("/api/tickets", json={"subject": "Second", "body": "Body two."})
    client.post("/api/tickets/1/approve")
    resp = client.get("/api/analytics")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 2
    assert body["by_status"] == {"approved": 1, "auto_replied": 1}
    assert body["by_category"] == {"shipping": 2}
    assert body["by_priority"] == {"medium": 2}
    assert body["auto_reply_rate"] == 0.5
    assert body["approval_rate"] == 0.5
    assert len(body["tickets_per_day"]) == 7
    assert body["tickets_per_day"][-1]["count"] == 2


def test_unknown_api_route_returns_404_json(client):
    resp = client.get("/api/does-not-exist")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Not found"


def test_spa_route_without_build_returns_503_or_index(client):
    resp = client.get("/login")
    # When frontend/dist is built, the SPA index is returned; otherwise a clear 503.
    assert resp.status_code in (200, 503)


def test_security_headers(client):
    resp = client.get("/api/health")
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert resp.headers["X-Frame-Options"] == "DENY"
