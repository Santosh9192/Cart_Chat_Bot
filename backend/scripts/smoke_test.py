"""Quick smoke test of the full pipeline without the API."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import rag

CASES = [
    ("Refund not received after 7 days", "I returned my wireless earbuds from order BC-12345 seven days ago. The refund of Rs. 1,999 is still not credited. Please check."),
    ("How long does standard delivery take?", "I want to order a smart watch. How many days does standard delivery take?"),
    ("Question about lunar mining", "Do you sell equipment for mining on the moon? My budget is Rs. 50,000."),
]

for subject, body in CASES:
    t0 = time.time()
    res = rag.answer_ticket(subject, body)
    print(f"\n=== {subject} ({time.time() - t0:.1f}s) ===")
    print(f"category={res['category']} ({res['category_confidence']})  priority={res['priority']}  top_sim={res['top_similarity']}")
    print(f"status={res['status']}  reasons={res['escalation_reasons']}")
    print("sources:", [s["section"] for s in res["sources"]])
    print("reply:", res["reply"])
