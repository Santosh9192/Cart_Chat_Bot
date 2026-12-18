"""Add a few sample tickets so a new dashboard is not empty. No LLM needed.

Run from backend/: python scripts/seed_demo.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import store

SAMPLES = [
    {
        "subject": "Refund not received after 7 days",
        "body": "I returned my wireless earbuds from order BC-12345 seven days ago. The refund of Rs. 1,999 is still not credited.",
        "customer_name": "Asha Rao",
        "customer_email": "asha@example.com",
        "result": {
            "category": "returns", "category_confidence": 0.88,
            "priority": "high", "priority_confidence": 0.81,
            "reply": "Refunds are processed within 5 to 7 business days after we receive the return.",
            "status": "auto_replied", "top_similarity": 0.62, "sources": [], "escalation_reasons": [],
        },
    },
    {
        "subject": "Order BC-55001 stuck for a week",
        "body": "Tracking for my laptop stand has not moved in 7 days. Please tell me where it is.",
        "customer_name": "Ravi Kumar",
        "customer_email": "ravi@example.com",
        "result": {
            "category": "shipping", "category_confidence": 0.91,
            "priority": "high", "priority_confidence": 0.77,
            "reply": "Your order is more than 3 business days late. Contact support with your order ID to open a courier trace. It takes up to 48 hours.",
            "status": "needs_human", "top_similarity": 0.55, "sources": [],
            "escalation_reasons": ["reply is vague or not specific"],
        },
    },
    {
        "subject": "Charged twice for one order",
        "body": "I see two charges of Rs. 2,499 on my statement for order BC-77120. Please refund one.",
        "customer_name": "Meera Shah",
        "customer_email": "meera@example.com",
        "result": {
            "category": "billing", "category_confidence": 0.86,
            "priority": "urgent", "priority_confidence": 0.74,
            "reply": "Duplicate charges are refunded to the original payment method within 5 to 7 business days.",
            "status": "approved", "top_similarity": 0.6, "sources": [], "escalation_reasons": [],
        },
    },
]


def main() -> None:
    added = 0
    for sample in SAMPLES:
        ticket = store.create_ticket(
            sample["subject"],
            sample["body"],
            sample["result"],
            customer_name=sample["customer_name"],
            customer_email=sample["customer_email"],
            channel="web",
        )
        if sample["result"]["status"] == "approved":
            store.update_ticket(ticket["id"], status="approved", reviewed_by="admin@brightcart.local")
        store.add_audit("admin@brightcart.local", "ticket.created", ticket["id"], "seed demo")
        added += 1
    print(f"Added {added} demo tickets.")


if __name__ == "__main__":
    main()
