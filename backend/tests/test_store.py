"""Unit tests for the SQLAlchemy ticket store."""
import pytest

from src import store


def sample_result(**overrides):
    result = {
        "category": "shipping",
        "category_confidence": 0.91,
        "priority": "high",
        "priority_confidence": 0.77,
        "reply": "Standard delivery takes 3 to 5 business days.",
        "status": "auto_replied",
        "sources": [{"title": "Shipping policy", "section": "Delivery times", "similarity": 0.7}],
        "escalation_reasons": [],
        "top_similarity": 0.7,
    }
    result.update(overrides)
    return result


def test_create_and_get_ticket():
    created = store.create_ticket("Late parcel", "Where is my order?", sample_result())
    assert created["id"] == 1
    assert created["subject"] == "Late parcel"
    assert created["category"] == "shipping"
    assert isinstance(created["sources"], list)
    assert created["sources"][0]["title"] == "Shipping policy"
    assert created["escalation_reasons"] == []
    assert created["edited_reply"] is None

    fetched = store.get_ticket(created["id"])
    assert fetched == created


def test_get_missing_ticket_returns_none():
    assert store.get_ticket(999) is None


def test_list_tickets_and_status_filter():
    store.create_ticket("A", "Body A", sample_result(status="auto_replied"))
    store.create_ticket("B", "Body B", sample_result(status="needs_human"))
    store.create_ticket("C", "Body C", sample_result(status="needs_human"))

    all_tickets = store.list_tickets()
    assert [t["id"] for t in all_tickets] == [3, 2, 1]

    human = store.list_tickets(status="needs_human")
    assert {t["subject"] for t in human} == {"B", "C"}

    assert store.list_tickets(status="approved") == []


def test_update_ticket():
    created = store.create_ticket("A", "Body A", sample_result(status="needs_human"))
    updated = store.update_ticket(created["id"], status="approved", edited_reply="Edited text")
    assert updated["status"] == "approved"
    assert updated["edited_reply"] == "Edited text"
    assert updated["updated_at"] >= created["updated_at"]


def test_update_ticket_missing_returns_none():
    assert store.update_ticket(1234, status="approved") is None


def test_update_ticket_rejects_unknown_field():
    created = store.create_ticket("A", "Body A", sample_result())
    with pytest.raises(ValueError):
        store.update_ticket(created["id"], subject="Hack")


def test_stats():
    store.create_ticket("A", "Body A", sample_result(status="auto_replied"))
    store.create_ticket("B", "Body B", sample_result(status="needs_human"))
    store.create_ticket("C", "Body C", sample_result(status="auto_replied"))

    s = store.stats()
    assert s["total"] == 3
    assert s["by_status"] == {"auto_replied": 2, "needs_human": 1}
    assert s["auto_reply_rate"] == pytest.approx(0.6667, abs=1e-4)


def test_stats_empty():
    assert store.stats() == {"total": 0, "by_status": {}, "auto_reply_rate": 0.0}


def test_analytics_empty():
    result = store.analytics()
    assert result["total"] == 0
    assert result["by_status"] == {}
    assert result["by_category"] == {}
    assert result["by_priority"] == {}
    assert result["escalation_reasons"] == {}
    assert result["auto_reply_rate"] == 0.0
    assert result["approval_rate"] == 0.0
    assert len(result["tickets_per_day"]) == 7
    assert all(day["count"] == 0 for day in result["tickets_per_day"])
    dates = [day["date"] for day in result["tickets_per_day"]]
    assert dates == sorted(dates)


def test_analytics_counts_and_reasons():
    store.create_ticket("A", "Body A", sample_result(status="auto_replied"))
    store.create_ticket("B", "Body B", sample_result(
        category="billing", priority="urgent", status="needs_human",
        escalation_reasons=[
            "low retrieval similarity (0.21)",
            "low retrieval similarity (0.15)",
            "low category confidence (0.11)",
            "LLM unavailable: Cannot reach Ollama at http://localhost:11434",
        ],
    ))
    created = store.create_ticket("C", "Body C", sample_result(
        category="returns", priority="low", status="needs_human",
        escalation_reasons=["answer not found in policies"],
    ))
    store.update_ticket(created["id"], status="approved")

    result = store.analytics()
    assert result["total"] == 3
    assert result["by_status"] == {"auto_replied": 1, "needs_human": 1, "approved": 1}
    assert result["by_category"] == {"shipping": 1, "billing": 1, "returns": 1}
    assert result["by_priority"] == {"high": 1, "urgent": 1, "low": 1}
    assert result["escalation_reasons"] == {
        "low retrieval similarity": 2,
        "low category confidence": 1,
        "LLM unavailable": 1,
        "answer not found in policies": 1,
    }
    assert result["auto_reply_rate"] == pytest.approx(0.3333, abs=1e-4)
    assert result["approval_rate"] == pytest.approx(0.3333, abs=1e-4)
    assert result["tickets_per_day"][-1]["count"] == 3


def test_analytics_unknown_category_and_bad_date():
    created = store.create_ticket("A", "Body A", {"status": "needs_human"})
    with store.SessionLocal() as session:
        ticket = session.get(store.Ticket, created["id"])
        ticket.created_at = "not-a-date"
        session.commit()

    result = store.analytics()
    assert result["by_category"] == {"unknown": 1}
    assert result["by_priority"] == {"unknown": 1}
    assert result["tickets_per_day"][-1]["count"] == 0

def test_list_tickets_search_and_paging():
    for i in range(4):
        store.create_ticket(f"Order {i}", f"Refund question {i}", sample_result())
    store.create_ticket("Shipping delay", "Where is my parcel?", sample_result())

    assert len(store.list_tickets(q="refund")) == 4
    assert len(store.list_tickets(q="parcel")) == 1
    assert store.count_tickets() == 5
    assert store.count_tickets(q="refund") == 4
    assert store.count_tickets(status="approved") == 0

    page = store.list_tickets(limit=2, offset=1)
    assert [t["id"] for t in page] == [4, 3]

    capped = store.list_tickets(limit=9999)
    assert len(capped) == 5


def test_category_filter():
    store.create_ticket("A", "Body A", sample_result(category="shipping"))
    store.create_ticket("B", "Body B", sample_result(category="billing"))
    assert [t["subject"] for t in store.list_tickets(category="billing")] == ["B"]
    assert store.count_tickets(category="billing") == 1


def test_update_ticket_reviewer_fields():
    created = store.create_ticket("A", "Body A", sample_result())
    updated = store.update_ticket(
        created["id"], status="approved", reviewed_by="agent@test.local", reviewed_at="2026-12-17T10:00:00+00:00"
    )
    assert updated["reviewed_by"] == "agent@test.local"
    assert updated["reviewed_at"] == "2026-12-17T10:00:00+00:00"


def test_user_crud():
    assert store.count_users() == 0
    created = store.create_user(" Agent@Test.LOCAL ", " Asha ", "hash-1", role="agent")
    assert created["email"] == "agent@test.local"
    assert created["name"] == "Asha"
    assert created["role"] == "agent"
    assert created["is_active"] is True
    assert "password_hash" not in created
    assert store.count_users() == 1

    record = store.get_user_with_hash("agent@test.local")
    assert record["password_hash"] == "hash-1"
    assert store.get_user_with_hash("missing@test.local") is None

    updated = store.update_user(created["id"], name="Asha K", role="admin")
    assert updated["name"] == "Asha K"
    assert updated["role"] == "admin"
    assert [u["email"] for u in store.list_users()] == ["agent@test.local"]

    with pytest.raises(ValueError):
        store.update_user(created["id"], role="owner")
    with pytest.raises(ValueError):
        store.update_user(created["id"], email="hack@test.local")
    assert store.update_user(999, name="X") is None


def test_random_password_length_and_charset():
    password = store.random_password()
    assert len(password) == 16
    assert password.isalnum()
