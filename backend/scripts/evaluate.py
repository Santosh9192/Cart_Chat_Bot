"""Evaluate the classifier and the RAG pipeline.

Run from backend/: python scripts/evaluate.py
Fast mode (classifier + retrieval only): python scripts/evaluate.py --fast
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from src import classifier, rag, vector_store
from src.classifier import METRICS_PATH
from src.config import TEST_CSV


def eval_classifier():
    if not METRICS_PATH.exists():
        print("No metrics yet. Run scripts/setup.py first.")
        return
    metrics = json.loads(METRICS_PATH.read_text())
    print("=== Classifier on held-out test set ===")
    print(f"Tickets: {metrics['tickets_total']} total, {metrics['tickets_train']} train, {metrics['tickets_test']} test")
    for target in ("category", "priority"):
        m = metrics[target]
        print(f"  {target:9s} accuracy={m['accuracy']:.2%}  macro F1={m['f1_macro']:.2%}")
        if "cv_macro_f1" in m:
            print(f"            cross-validation macro F1={m['cv_macro_f1']:.2%} (C={m.get('C')})")


# Hand-written tickets, not from the templates. Different words, lengths, and styles.
UNSEEN = [
    ("My card was debited twice for the same order", "I see two charges of Rs. 2,499 on my statement for order BC-77120. Please refund one.", "billing", "high"),
    ("Card charged after I cancelled the order", "I cancelled order BC-44120 and got a confirmation mail, but the amount of Rs. 1,999 was still taken from my card. Please return my money.", "billing", "high"),
    ("Where is my tax invoice?", "I need the GST bill for my company purchase of Rs. 8,999 from last week. Please email it.", "billing", "low"),
    ("Discount missing on the bill", "Your ad promised 20 percent off, but the receipt for my order shows the full price. Kindly fix this.", "billing", "medium"),
    ("Wallet money vanished after payment failed", "I tried paying Rs. 799 from my BrightCart wallet. The payment showed failed, but the wallet balance went down. Refund it.", "billing", "high"),
    ("Did not get my cashback", "The offer said ten percent back in the wallet for orders above Rs. 1,000. I ordered a robot vacuum and got no cashback yet.", "billing", "medium"),
    ("The app freezes when I open my orders", "After the last update the BrightCart app stops responding on the orders screen. I cannot see my order BC-22910.", "technical", "medium"),
    ("Headphones won't connect", "My new wireless earbuds do not show up on my phone's Bluetooth list at all, even after resetting the case.", "technical", "medium"),
    ("Page error while paying", "Each time I tap Pay Now the site shows a server error and sends me back to the cart. Tried three times.", "technical", "high"),
    ("Watch screen blank", "My fitness band powers on but the display stays black. I charged it fully overnight.", "technical", "medium"),
    ("Cannot download the app update", "The Play Store shows installing forever for the BrightCart update. I cleared cache and storage but it hangs.", "technical", "low"),
    ("Website search shows nothing", "When I search for smart bulb on your website it returns zero results, but the product page opens from a direct link.", "technical", "low"),
    ("I forgot my password and the reset link is dead", "The reset email arrives but the link says expired. I need to log in today to cancel an order.", "account", "high"),
    ("My account got broken into", "I woke up to see a new delivery address saved and a login alert from Delhi. I live in Pune. Freeze the account.", "account", "urgent"),
    ("Can't change email address", "The settings page does not let me edit my email. My old company email is deactivating next week.", "account", "medium"),
    ("Login code goes to dead number", "I changed my SIM and the one-time code for sign in is sent to the old one. Please help me update it.", "account", "high"),
    ("Remove my profile photo and details", "I want my personal information and photo removed from my BrightCart profile. How do I request that?", "account", "low"),
    ("Locked out after too many tries", "I typed the wrong PIN a few times on my phone and now the account says temporarily blocked. Can you unlock me soon?", "account", "high"),
    ("My parcel has been stuck for a week", "Order BC-55001 was shipped 7 days ago and the tracking has not updated. Please tell me where my laptop stand is.", "shipping", "high"),
    ("Can you send it to my office instead?", "I work weekdays, nobody is at home. Please deliver the speaker to my office address in Andheri.", "shipping", "medium"),
    ("Delivery man never turned up", "They said the parcel would come between 10 and 1 today. Nobody rang the bell or called. Please reschedule.", "shipping", "medium"),
    ("Will it reach before Diwali?", "I ordered a gift for my sister and need it before Diwali next week. Is the delivery date guaranteed?", "shipping", "medium"),
    ("Why is the courier charging extra?", "The delivery agent asked me for Rs. 50 extra at the door for shipping. My order already included delivery charges.", "shipping", "high"),
    ("Wrong city on my order", "My order shows Mumbai as the destination, but I live in Surat. Can it be corrected before dispatch?", "shipping", "high"),
    ("The speaker arrived broken", "The bluetooth speaker in order BC-88231 is cracked and does not charge. I want a replacement.", "returns", "urgent"),
    ("Returned it but no money yet", "The pickup agent collected my fitness band two weeks ago. The refund of Rs. 2,499 has still not come to my bank.", "returns", "high"),
    ("Got the wrong model", "I paid for wireless earbuds but received a phone charger. Please exchange it for the right item or return my money.", "returns", "high"),
    ("Pickup date passed and nobody came", "My return pickup for the tablet cover was set for Monday. It is Thursday and the parcel is still lying at home.", "returns", "high"),
    ("Can I send back an item I bought in the sale?", "The laptop stand was bought during the sale and is sealed. Am I allowed to send it back?", "returns", "low"),
    ("Missing ear tips in the box", "The earbuds box in my order had no spare ear tips or charging cable inside. Kindly ship the missing parts.", "returns", "medium"),
    ("Is there a warranty on the smart watch?", "How many months of warranty does the smart watch come with, and what does BrightCart Care cover?", "general", "low"),
    ("Need 50 power banks for our office", "We run a small office and want 50 power banks with our logo printed. Do you do corporate gifting and what is the price?", "general", "medium"),
    ("Is the robot vacuum good for pet hair?", "I have two dogs. Can your robot vacuum handle pet hair on a tiled floor? Any customer reviews?", "general", "low"),
    ("Become a seller on BrightCart", "Our brand makes fitness bands and we would like to list them on BrightCart. How can we apply as a seller?", "general", "low"),
    ("Price fell by Rs. 500 just after I bought", "I ordered a smart watch for Rs. 3,999 two days back and today it is Rs. 3,499. Can I get the difference back?", "general", "medium"),
    ("Will you exchange my old keyboard for a discount?", "Do you have a buyback scheme if I give back my old mechanical keyboard when buying a new one?", "general", "low"),
]


def eval_unseen():
    print(f"\n=== Classifier on {len(UNSEEN)} hand-written tickets (not from templates) ===")
    correct_cat = correct_pri = 0
    for subject, body, cat, pri in UNSEEN:
        pred = classifier.predict(subject, body)
        ok_cat = pred["category"] == cat
        ok_pri = pred["priority"] == pri
        correct_cat += ok_cat
        correct_pri += ok_pri
        print(
            f"  {'OK ' if ok_cat else 'MISS'} cat={pred['category']:<9s} (true {cat:<9s})"
            f"  pri={pred['priority']:<6s} (true {pri:<6s}) | {subject}"
        )
    n = len(UNSEEN)
    print(f"  Category accuracy: {correct_cat}/{n} ({correct_cat / n:.1%})")
    print(f"  Priority accuracy: {correct_pri}/{n} ({correct_pri / n:.1%})")


def eval_rag(fast: bool = False):
    df = pd.read_csv(TEST_CSV).head(20)
    print("\n=== RAG retrieval on 20 test tickets ===")
    sims = []
    for _, row in df.iterrows():
        hits = vector_store.search(f"{row['subject']}. {row['body']}", k=4)
        sims.append(hits[0]["similarity"])
    print(f"  Average top-1 similarity: {sum(sims) / len(sims):.3f}")
    print(f"  Above guard threshold ({rag.MIN_RETRIEVAL_SIMILARITY}): {sum(s >= rag.MIN_RETRIEVAL_SIMILARITY for s in sims)}/{len(sims)}")

    if fast:
        return
    print("\n=== Full pipeline on 3 sample tickets (LLM) ===")
    for _, row in df.head(3).iterrows():
        result = rag.answer_ticket(row["subject"], row["body"])
        print(f"\nTicket: {row['subject']}  (true: {row['category']}/{row['priority']})")
        print(f"  Predicted: {result['category']} ({result['category_confidence']:.2f}) / {result['priority']} ({result['priority_confidence']:.2f})")
        print(f"  Top similarity: {result['top_similarity']}  Status: {result['status']}")
        print(f"  Reply: {result['reply']}")


if __name__ == "__main__":
    eval_classifier()
    eval_unseen()
    eval_rag(fast="--fast" in sys.argv)
