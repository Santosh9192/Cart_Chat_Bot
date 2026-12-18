"""Unit tests for the synthetic ticket generator."""
import pandas as pd

from src import data_gen
from src.config import CATEGORIES, PRIORITIES


def _template_count() -> int:
    return sum(len(templates) for templates in data_gen.TEMPLATES.values())


def test_templates_cover_all_categories():
    assert set(data_gen.TEMPLATES) == set(CATEGORIES)
    counts = {category: len(templates) for category, templates in data_gen.TEMPLATES.items()}
    assert min(counts.values()) >= 25, counts
    assert len(set(counts.values())) == 1, counts
    for category, templates in data_gen.TEMPLATES.items():
        for subject, body, priority in templates:
            assert subject.strip() and body.strip()
            assert priority in PRIORITIES


def test_generate_size_columns_and_values():
    df = data_gen.generate(n_per_template=2, seed=1)
    assert list(df.columns) == ["ticket_id", "subject", "body", "category", "priority"]
    assert len(df) == 2 * _template_count()
    assert set(df["category"]) == set(CATEGORIES)
    assert set(df["priority"]) <= set(PRIORITIES)
    assert df["ticket_id"].is_unique
    assert not df["subject"].str.contains("{").any()
    assert not df["body"].str.contains("{").any()
    assert df["category"].value_counts().nunique() == 1
    # Greetings and closing phrases make the ticket bodies more natural.
    assert df["body"].str.len().mean() > 40


def test_generate_is_deterministic_with_seed():
    a = data_gen.generate(n_per_template=1, seed=5)
    b = data_gen.generate(n_per_template=1, seed=5)
    c = data_gen.generate(n_per_template=1, seed=6)
    pd.testing.assert_frame_equal(a, b)
    assert not a.equals(c)


def test_main_writes_csv(tmp_path, monkeypatch):
    out = tmp_path / "tickets.csv"
    monkeypatch.setattr(data_gen, "TICKETS_CSV", out)
    data_gen.main()
    df = pd.read_csv(out)
    assert len(df) == 9 * _template_count()
