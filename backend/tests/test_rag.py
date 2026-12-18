"""Unit tests for the RAG pipeline and its confidence guard."""
import pytest

from src import llm, rag

HIT = {
    "text": "Standard delivery takes 3 to 5 business days after dispatch.",
    "source": "03_shipping.md",
    "title": "Shipping policy",
    "section": "Delivery times",
    "similarity": 0.82,
}
GROUNDED_REPLY = "Standard delivery takes 3 to 5 business days after dispatch."


def fake_prediction(category_confidence=0.9, priority_confidence=0.8):
    return {
        "category": "shipping",
        "category_confidence": category_confidence,
        "category_probabilities": {"shipping": category_confidence},
        "priority": "medium",
        "priority_confidence": priority_confidence,
        "priority_probabilities": {"medium": priority_confidence},
    }


@pytest.fixture
def fake_pipeline(monkeypatch):
    """Patch classifier, retriever, and LLM so tests do not load real models."""
    state = {"pred": fake_prediction(), "hits": [HIT], "reply": GROUNDED_REPLY, "error": None}

    monkeypatch.setattr(rag.classifier, "predict", lambda subject, body: state["pred"])
    monkeypatch.setattr(rag, "retrieve", lambda query, k=4: state["hits"])

    def fake_chat(messages, max_new_tokens=220):
        if state["error"]:
            raise state["error"]
        return state["reply"]

    monkeypatch.setattr(rag.llm, "chat", fake_chat)
    return state


def test_grounded_answer_is_auto_replied(fake_pipeline):
    result = rag.answer_ticket("Delivery time", "How long does standard delivery take?")
    assert result["status"] == "auto_replied"
    assert result["escalation_reasons"] == []
    assert result["reply"] == GROUNDED_REPLY
    assert result["top_similarity"] == 0.82
    assert result["grounding_overlap"] == 1.0
    assert result["llm"] == llm.active_provider()


def test_low_category_confidence_escalates(fake_pipeline):
    fake_pipeline["pred"] = fake_prediction(category_confidence=0.1)
    result = rag.answer_ticket("Delivery time", "How long does standard delivery take?")
    assert result["status"] == "needs_human"
    assert any("low category confidence" in r for r in result["escalation_reasons"])


def test_low_similarity_escalates(fake_pipeline):
    fake_pipeline["hits"] = [{**HIT, "similarity": 0.05}]
    result = rag.answer_ticket("Delivery time", "How long does standard delivery take?")
    assert result["status"] == "needs_human"
    assert any("low retrieval similarity" in r for r in result["escalation_reasons"])


def test_no_answer_reply_escalates(fake_pipeline):
    fake_pipeline["reply"] = "I do not have this information in our policies."
    result = rag.answer_ticket("Moon mining", "Do you deliver to the moon?")
    assert result["status"] == "needs_human"
    assert "answer not found in policies" in result["escalation_reasons"]


def test_vague_reply_escalates(fake_pipeline):
    fake_pipeline["reply"] = "We will investigate your delivery and get back to you."
    result = rag.answer_ticket("Delivery time", "How long does standard delivery take?")
    assert result["status"] == "needs_human"
    assert "reply is vague or not specific" in result["escalation_reasons"]


def test_ungrounded_reply_escalates(fake_pipeline):
    fake_pipeline["reply"] = "Your parcel will arrive by helicopter tomorrow morning."
    result = rag.answer_ticket("Delivery time", "How long does standard delivery take?")
    assert result["status"] == "needs_human"
    assert any("not grounded in policies" in r for r in result["escalation_reasons"])


def test_llm_unavailable_escalates_with_fallback(fake_pipeline):
    fake_pipeline["error"] = llm.LLMError("server down")
    result = rag.answer_ticket("Delivery time", "How long does standard delivery take?")
    assert result["status"] == "needs_human"
    assert result["reply"] == rag.FALLBACK_ANSWER
    assert any(r.startswith("LLM unavailable") for r in result["escalation_reasons"])


def test_grounding_overlap():
    hits = [{"text": "Refunds are processed within 7 business days after approval."}]
    assert rag.grounding_overlap("Refunds are processed within 7 business days.", hits) == 1.0
    assert rag.grounding_overlap("", hits) == 0.0
    assert rag.grounding_overlap("Volcano insurance covers alien attacks.", hits) == 0.0
