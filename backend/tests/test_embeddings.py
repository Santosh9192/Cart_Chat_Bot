"""Unit tests for the embedding model wrapper (loads the real MiniLM model)."""
import pytest

from src import embeddings


def test_embed_text_returns_normalized_vector():
    vec = embeddings.embed_text("How long does standard delivery take?")
    assert isinstance(vec, list)
    assert len(vec) == 384
    assert all(isinstance(v, float) for v in vec)
    norm = sum(v * v for v in vec) ** 0.5
    assert norm == pytest.approx(1.0, abs=1e-3)


def test_embed_texts_batch_matches_single():
    texts = ["refund policy", "shipping policy"]
    batch = embeddings.embed_texts(texts)
    assert len(batch) == 2
    assert batch[0] == pytest.approx(embeddings.embed_text(texts[0]), abs=1e-5)
    assert batch[1] == pytest.approx(embeddings.embed_text(texts[1]), abs=1e-5)
    assert batch[0] != pytest.approx(batch[1], abs=1e-3)
