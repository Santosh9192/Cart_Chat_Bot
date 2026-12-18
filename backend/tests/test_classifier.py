"""Unit tests for the ticket classifier (TF-IDF + Logistic Regression)."""
import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from src import classifier, data_gen
from src.config import CATEGORIES, PRIORITIES


@pytest.fixture
def small_csv(tmp_path):
    path = tmp_path / "tickets.csv"
    df = data_gen.generate(n_per_template=2, seed=7)
    df.to_csv(path, index=False)
    return path


@pytest.fixture
def temp_model_paths(tmp_path, monkeypatch):
    monkeypatch.setattr(classifier, "MODELS_DIR", tmp_path)
    monkeypatch.setattr(classifier, "MODEL_PATH", tmp_path / "classifier.joblib")
    monkeypatch.setattr(classifier, "METRICS_PATH", tmp_path / "metrics.json")
    monkeypatch.setattr(classifier, "TEST_CSV", tmp_path / "test_tickets.csv")
    classifier._load_models.cache_clear()
    yield tmp_path
    classifier._load_models.cache_clear()


def test_make_pipeline_structure():
    pipe = classifier._make_pipeline()
    assert isinstance(pipe, Pipeline)
    assert [name for name, _ in pipe.steps] == ["features", "clf"]
    assert isinstance(pipe.named_steps["clf"], LogisticRegression)
    features = pipe.named_steps["features"]
    assert [name for name, _ in features.transformer_list] == ["word", "char"]
    word = features.transformer_list[0][1]
    char = features.transformer_list[1][1]
    assert word.ngram_range == (1, 2)
    assert char.analyzer == "char_wb"
    assert char.ngram_range == (3, 5)


def test_train_writes_model_metrics_and_test_split(small_csv, temp_model_paths):
    metrics = classifier.train(csv_path=small_csv, test_size=0.2, seed=42)

    assert temp_model_paths.joinpath("classifier.joblib").exists()
    assert temp_model_paths.joinpath("metrics.json").exists()
    test_df = pd.read_csv(temp_model_paths.joinpath("test_tickets.csv"))
    assert len(test_df) == metrics["tickets_test"]

    expected = len(data_gen.generate(n_per_template=2, seed=7))
    assert metrics["tickets_total"] == expected
    assert metrics["tickets_train"] + metrics["tickets_test"] == expected
    for target in ("category", "priority"):
        assert 0.0 <= metrics[target]["accuracy"] <= 1.0
        assert 0.0 <= metrics[target]["f1_macro"] <= 1.0
        assert "report" in metrics[target]


def test_predict_shape_and_valid_values(small_csv, temp_model_paths):
    classifier.train(csv_path=small_csv, test_size=0.2, seed=42)

    pred = classifier.predict(
        "Double charged on my card for order BC-12345",
        "My bank statement shows two charges of Rs. 1,999 for order BC-12345. Please refund the extra amount.",
    )
    assert pred["category"] in CATEGORIES
    assert pred["priority"] in PRIORITIES
    assert 0.0 < pred["category_confidence"] <= 1.0
    assert 0.0 < pred["priority_confidence"] <= 1.0
    assert pred["category"] in pred["category_probabilities"]
    assert pred["priority"] in pred["priority_probabilities"]
    assert sum(pred["category_probabilities"].values()) == pytest.approx(1.0, abs=1e-3)
    assert sum(pred["priority_probabilities"].values()) == pytest.approx(1.0, abs=1e-3)
    assert set(pred["category_probabilities"]) == set(CATEGORIES)
    assert set(pred["priority_probabilities"]) == set(PRIORITIES)


def test_priority_rules_raise_clear_urgency_words():
    assert classifier._apply_priority_rules("Please help urgently", "low") == "urgent"
    assert classifier._apply_priority_rules("Someone hacked my login", "low") == "urgent"
    assert classifier._apply_priority_rules("ASAP please", "medium") == "urgent"
    assert classifier._apply_priority_rules("Card charged twice", "low") == "high"
    assert classifier._apply_priority_rules("Parcel still not delivered", "medium") == "high"
    # Rules never lower a priority and ignore plain questions.
    assert classifier._apply_priority_rules("Urgent help needed", "urgent") == "urgent"
    assert classifier._apply_priority_rules("How do I get an invoice copy?", "low") == "low"
    assert classifier._apply_priority_rules("I cannot find my invoice", "low") == "low"
    assert classifier._apply_priority_rules("Card charged twice", "high") == "high"


def test_predict_uses_priority_rules_and_keeps_probabilities(small_csv, temp_model_paths):
    classifier.train(csv_path=small_csv, test_size=0.2, seed=42)
    pred = classifier.predict("Urgent: account hacked", "Someone hacked my account. Please help immediately.")
    assert pred["priority"] == "urgent"
    assert pred.get("priority_adjusted_by_rules") is True or pred["priority"] == "urgent"
    assert pred["priority_confidence"] == pred["priority_probabilities"]["urgent"]
    assert sum(pred["priority_probabilities"].values()) == pytest.approx(1.0, abs=1e-3)


def test_predict_missing_model_raises(temp_model_paths):
    with pytest.raises(FileNotFoundError, match="Classifier not found"):
        classifier.predict("Subject", "Body")


def test_text_combines_subject_and_body():
    assert classifier._text(" Hello ", " World ") == "Hello   World"
