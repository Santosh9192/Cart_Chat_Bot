"""Train and load the ticket classifier (category + priority)."""
import json
from functools import lru_cache

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import FeatureUnion, Pipeline

from src.config import CATEGORIES, MODELS_DIR, PRIORITIES, TEST_CSV, TICKETS_CSV

MODEL_PATH = MODELS_DIR / "classifier.joblib"
METRICS_PATH = MODELS_DIR / "metrics.json"

PRIORITY_ORDER = {"low": 0, "medium": 1, "high": 2, "urgent": 3}

# Clear urgency words in the customer text. They only raise the ML priority, never lower it.
URGENT_CUES = (
    "urgent", "immediate", "right away", "right now", "asap", "as soon as possible",
    "emergency", "hacked", "broken into", "compromised", "unauthorized", "stolen",
    "lost my phone", "lost access", "cannot wait", "freeze the account", "block my account",
)
HIGH_CUES = (
    "still not", "not received", "not credited", "not resolved", "not fixed",
    "charged twice", "double charged", "deducted twice", "debited twice", "paid twice",
    "payment failed", "failed", "blocked", "locked out", "stuck", "late by", "delayed",
    "damaged", "cracked", "not working", "does not work", "doesn't work",
    "won't turn on", "will not turn on", "rejected", "missing from the box",
    "expires tomorrow", "expiring tomorrow",
)


def _apply_priority_rules(text: str, priority: str) -> str:
    """Raise priority when the text has clear urgency words."""
    low = text.lower()
    if any(cue in low for cue in URGENT_CUES):
        return "urgent"
    if PRIORITY_ORDER.get(priority, 0) < PRIORITY_ORDER["high"] and any(cue in low for cue in HIGH_CUES):
        return "high"
    return priority


def _make_pipeline():
    features = FeatureUnion([
        ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1)),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=2)),
    ])
    return Pipeline([
        ("features", features),
        ("clf", LogisticRegression(max_iter=2000, C=5.0, class_weight="balanced")),
    ])


def _text(subject: str, body: str) -> str:
    return f"{subject} {body}".strip()


def train(
    csv_path=TICKETS_CSV,
    test_size: float = 0.2,
    seed: int = 42,
    extra_rows: list[dict] | None = None,
) -> dict:
    """Train the models. extra_rows are human-corrected tickets (subject, body, category, priority)."""
    df = pd.read_csv(csv_path)
    if extra_rows:
        extra = pd.DataFrame(extra_rows, columns=["subject", "body", "category", "priority"]).dropna()
        extra = extra[extra["category"].isin(CATEGORIES) & extra["priority"].isin(PRIORITIES)]
        if len(extra):
            df = pd.concat([df[["subject", "body", "category", "priority"]], extra], ignore_index=True)
    texts = [_text(s, b) for s, b in zip(df["subject"], df["body"])]
    X_train, X_test, y_train, y_test = train_test_split(texts, df, test_size=test_size, random_state=seed, stratify=df["category"])
    X_test = [_text(s, b) for s, b in zip(y_test["subject"], y_test["body"])]
    X_test = list(X_test)

    models = {}
    metrics = {"tickets_total": int(len(df)), "tickets_train": int(len(X_train)), "tickets_test": int(len(X_test))}
    for target in ("category", "priority"):
        pipe = _make_pipeline()
        pipe.fit(X_train, y_train[target])
        pred = pipe.predict(X_test)
        metrics[target] = {
            "accuracy": round(float(accuracy_score(y_test[target], pred)), 4),
            "f1_macro": round(float(f1_score(y_test[target], pred, average="macro")), 4),
            "report": classification_report(y_test[target], pred, output_dict=True),
        }
        models[target] = pipe
        print(f"[{target}] accuracy={metrics[target]['accuracy']} f1_macro={metrics[target]['f1_macro']}")

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(models, MODEL_PATH)
    METRICS_PATH.write_text(json.dumps(metrics, indent=2))
    y_test.reset_index(drop=True).to_csv(TEST_CSV, index=False)
    _load_models.cache_clear()
    print(f"Saved model -> {MODEL_PATH}")
    return metrics


@lru_cache(maxsize=1)
def _load_models():
    if not MODEL_PATH.exists():
        raise FileNotFoundError("Classifier not found. Run: python -m src.classifier")
    return joblib.load(MODEL_PATH)


def predict(subject: str, body: str) -> dict:
    models = _load_models()
    text = _text(subject, body)
    out = {}
    for target in ("category", "priority"):
        pipe = models[target]
        proba = pipe.predict_proba([text])[0]
        idx = int(proba.argmax())
        out[target] = str(pipe.classes_[idx])
        out[f"{target}_confidence"] = round(float(proba[idx]), 4)
        out[f"{target}_probabilities"] = {str(c): round(float(p), 4) for c, p in zip(pipe.classes_, proba)}
    model_priority = out["priority"]
    final_priority = _apply_priority_rules(text, model_priority)
    if final_priority != model_priority:
        out["priority"] = final_priority
        out["priority_confidence"] = out["priority_probabilities"][final_priority]
        out["priority_adjusted_by_rules"] = True
    return out


if __name__ == "__main__":
    train()
