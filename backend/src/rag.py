"""RAG pipeline: retrieve policy chunks, call the LLM, apply the confidence guard."""
import re

from src import classifier, llm, vector_store
from src.config import (
    MIN_CATEGORY_CONFIDENCE,
    MIN_GROUNDING_OVERLAP,
    MIN_RETRIEVAL_SIMILARITY,
    TOP_K,
)

SYSTEM_PROMPT = (
    "You are a support agent for BrightCart, an online electronics store. "
    "Answer the customer's question with the policy context. "
    "The context is the company policy. Start with the direct answer from the context. "
    "Use the exact facts, numbers, and time limits from the context. "
    "Do not add facts that are not in the context. "
    "If a verified order record is given, use only those facts for the order status, items, and dates. "
    "Never guess an order status. If no order record is given, do not state an order status. "
    "Keep the reply to 2 to 4 short sentences in simple English. "
    "If the context has no answer, say that you do not have this information "
    "and that the ticket goes to a human agent."
)

FALLBACK_ANSWER = "I do not have this information in our policies. I am passing your ticket to a human agent."

NO_ANSWER_MARKERS = [
    "do not have this information",
    "don't have this information",
    "do not have enough information",
    "not in the provided context",
    "not mentioned in the context",
    "cannot find this information",
    "no information in the policies",
    "not in our policies",
    "passing your ticket to a human",
]

VAGUE_MARKERS = [
    "we will investigate",
    "will look into",
    "we will get back",
    "we apologize for the inconvenience",
    "we appreciate you bringing this matter",
    "please contact our customer service for further assistance",
]

STOPWORDS = {
    "the", "and", "for", "are", "but", "not", "you", "your", "our", "with", "this", "that",
    "will", "have", "has", "can", "from", "they", "them", "their", "please", "about", "into",
    "would", "should", "could", "there", "here", "what", "when", "where", "which", "been",
    "were", "was", "may", "must", "also", "any", "all", "its", "his", "her", "she", "him",
    "order", "customer", "brightcart", "support", "help", "thanks", "thank", "dear", "sir",
    "madam", "hi", "hello", "regards", "team", "issued", "within", "after", "before", "days",
    "time", "more", "than", "only", "very", "just", "like", "make", "made", "need", "want",
}


def _content_words(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w for w in words if len(w) > 3 and w not in STOPWORDS}


def grounding_overlap(reply: str, hits: list[dict], extra_text: str = "") -> float:
    """Share of the reply's content words that appear in the retrieved context."""
    reply_words = _content_words(reply)
    if not reply_words:
        return 0.0
    context_words = _content_words(extra_text) if extra_text else set()
    for h in hits:
        context_words |= _content_words(h["text"])
    return round(len(reply_words & context_words) / len(reply_words), 4)


def retrieve(query: str, k: int = TOP_K) -> list[dict]:
    return vector_store.search(query, k=k)


def _order_block(order: dict | None) -> str:
    """Text form of a verified order record for the LLM prompt."""
    if not order:
        return ""
    labels = [
        ("order_id", "Order"),
        ("status", "Status"),
        ("items", "Items"),
        ("total", "Total"),
        ("placed_at", "Placed"),
        ("shipped_at", "Shipped"),
        ("delivered_at", "Delivered"),
    ]
    lines = [f"{label}: {order[key]}" for key, label in labels if order.get(key) not in (None, "")]
    return "Verified order record (from the shop order list):\n" + "\n".join(lines)


def _build_messages(subject: str, body: str, hits: list[dict], order: dict | None = None) -> list[dict]:
    context = "\n\n".join(
        f"[Source: {h['title']} - {h['section']}]\n{h['text']}" for h in hits
    )
    order_text = _order_block(order)
    parts = [f"Policy context:\n{context}"]
    if order_text:
        parts.append(order_text)
    parts.append(f"Customer ticket:\nSubject: {subject}\nMessage: {body}")
    parts.append("Write the reply to the customer now.")
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": "\n\n".join(parts)},
    ]


def _looks_like_no_answer(reply: str) -> bool:
    low = reply.lower()
    return any(marker in low for marker in NO_ANSWER_MARKERS)


def answer_ticket(subject: str, body: str, order: dict | None = None) -> dict:
    """Classify the ticket, retrieve policies, draft a reply, and decide the route.

    Pass `order` (a verified order record) to let the reply use real order facts.
    """
    pred = classifier.predict(subject, body)
    query = f"{subject}. {body}"
    hits = retrieve(query, k=TOP_K)
    top_similarity = hits[0]["similarity"] if hits else 0.0
    order_text = _order_block(order)

    llm_error = None
    try:
        reply = llm.chat(_build_messages(subject, body, hits, order))
    except llm.LLMError as exc:
        reply = FALLBACK_ANSWER
        llm_error = str(exc)

    grounding = 0.0
    reasons = []
    if pred["category_confidence"] < MIN_CATEGORY_CONFIDENCE:
        reasons.append(f"low category confidence ({pred['category_confidence']})")
    if top_similarity < MIN_RETRIEVAL_SIMILARITY:
        reasons.append(f"low retrieval similarity ({top_similarity})")
    if llm_error:
        reasons.append(f"LLM unavailable: {llm_error}")
    else:
        no_answer = _looks_like_no_answer(reply)
        vague = any(marker in reply.lower() for marker in VAGUE_MARKERS)
        grounding = grounding_overlap(reply, hits, extra_text=order_text)
        if no_answer:
            reasons.append("answer not found in policies")
        elif vague:
            reasons.append("reply is vague or not specific")
        elif grounding < MIN_GROUNDING_OVERLAP:
            reasons.append(f"reply not grounded in policies (overlap {grounding})")

    auto_reply = len(reasons) == 0

    return {
        "category": pred["category"],
        "category_confidence": pred["category_confidence"],
        "category_probabilities": pred["category_probabilities"],
        "priority": pred["priority"],
        "priority_confidence": pred["priority_confidence"],
        "priority_probabilities": pred["priority_probabilities"],
        "reply": reply,
        "sources": hits,
        "top_similarity": top_similarity,
        "grounding_overlap": grounding,
        "status": "auto_replied" if auto_reply else "needs_human",
        "escalation_reasons": reasons,
        "llm": llm.active_provider(),
    }


def ask_docs(question: str) -> dict:
    """Direct question answering over the policy documents."""
    hits = retrieve(question, k=TOP_K)
    messages = _build_messages("Policy question", question, hits)
    reply = llm.chat(messages)
    return {
        "question": question,
        "answer": reply,
        "sources": hits,
        "top_similarity": hits[0]["similarity"] if hits else 0.0,
    }
