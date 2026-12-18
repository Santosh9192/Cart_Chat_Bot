"""Retrain the classifier with the built-in dataset plus tickets corrected by agents.

Run from backend/: python scripts/retrain.py
After it finishes, restart the API server to load the new model.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import classifier, store
from src.config import CATEGORIES, PRIORITIES


def corrected_rows() -> list[dict]:
    """Tickets where a human saved a corrected category or priority."""
    rows = []
    for ticket in store.list_tickets():
        if ticket.get("corrected_category") or ticket.get("corrected_priority"):
            category = ticket.get("corrected_category") or ticket.get("category")
            priority = ticket.get("corrected_priority") or ticket.get("priority")
            if category in CATEGORIES and priority in PRIORITIES:
                rows.append({
                    "subject": ticket["subject"],
                    "body": ticket["body"],
                    "category": category,
                    "priority": priority,
                })
    return rows


def main() -> None:
    rows = corrected_rows()
    print(f"Found {len(rows)} human-corrected ticket(s) to add to the training data.")
    metrics = classifier.train(extra_rows=rows)
    print(f"\nTrained on {metrics['tickets_total']} tickets ({metrics['tickets_train']} train, {metrics['tickets_test']} test).")
    print("Restart the API server to use the new model.")


if __name__ == "__main__":
    main()
