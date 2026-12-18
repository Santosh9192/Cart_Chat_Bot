"""Unit tests for the Chroma vector store and document loading."""
import re
import zlib

import chromadb
import pytest

from src import vector_store


def fake_embed(texts: list[str]) -> list[list[float]]:
    """Deterministic bag-of-words embedding (no ML model needed)."""
    vectors = []
    for text in texts:
        vec = [0.0] * 32
        for word in re.findall(r"[a-z]+", text.lower()):
            vec[zlib.crc32(word.encode()) % 32] += 1.0
        norm = sum(v * v for v in vec) ** 0.5 or 1.0
        vectors.append([v / norm for v in vec])
    return vectors


@pytest.fixture
def temp_docs(tmp_path, monkeypatch):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "01_shipping.md").write_text(
        "# Shipping Information\n\n## Delivery times\nStandard delivery takes 3 to 5 business days.\n\n"
        "## Delayed delivery\nIf an order is more than 3 business days late, contact support.\n",
        encoding="utf-8",
    )
    (docs / "02_refunds.md").write_text(
        "# Refund Policy\n\n## Refund timelines\nRefunds are processed within 5 to 7 business days.\n",
        encoding="utf-8",
    )

    import pymupdf

    pdf_path = docs / "03_warranty_policy.pdf"
    pdf = pymupdf.open()
    page = pdf.new_page()
    page.insert_text((72, 72), "Warranty covers manufacturing defects for 12 months. Extended warranty is optional.")
    pdf.save(pdf_path)
    pdf.close()

    monkeypatch.setattr(vector_store, "DOCS_DIR", docs)
    monkeypatch.setattr(vector_store, "embed_texts", fake_embed)
    monkeypatch.setattr(vector_store, "embed_text", lambda text: fake_embed([text])[0])
    monkeypatch.setattr(
        vector_store,
        "_client",
        lambda: chromadb.PersistentClient(path=str(tmp_path / "chroma")),
    )
    vector_store._collection.cache_clear()
    yield docs
    vector_store._collection.cache_clear()


def test_load_chunks_reads_markdown_and_pdf(temp_docs):
    chunks = vector_store.load_chunks()
    sources = {c["source"] for c in chunks}
    assert sources == {"01_shipping.md", "02_refunds.md", "03_warranty_policy.pdf"}

    shipping = [c for c in chunks if c["source"] == "01_shipping.md"]
    assert {c["section"] for c in shipping} == {"Delivery times", "Delayed delivery"}
    assert all(c["title"] == "Shipping Information" for c in shipping)
    assert any("3 to 5 business days" in c["text"] for c in shipping)

    pdf_chunks = [c for c in chunks if c["source"] == "03_warranty_policy.pdf"]
    assert len(pdf_chunks) == 1
    assert pdf_chunks[0]["title"] == "03 Warranty Policy"
    assert pdf_chunks[0]["section"] == "Page 1"
    assert "Warranty covers manufacturing defects" in pdf_chunks[0]["text"]


def test_load_chunks_ignores_unsupported_files(temp_docs):
    (temp_docs / "notes.txt").write_text("Ignore me.", encoding="utf-8")
    sources = {c["source"] for c in vector_store.load_chunks()}
    assert "notes.txt" not in sources


def test_build_index_and_search(temp_docs):
    n = vector_store.build_index()
    assert n == len(vector_store.load_chunks())
    assert vector_store.collection_count() == n

    hits = vector_store.search("How long does standard delivery take?", k=2)
    assert len(hits) == 2
    assert hits[0]["section"] == "Delivery times"
    assert 0.0 <= hits[0]["similarity"] <= 1.0
    assert hits[0]["citation"] == "Shipping Information - Delivery times"
    assert hits[0]["similarity"] >= hits[1]["similarity"]

    refund_hits = vector_store.search("refund timeline", k=1)
    assert refund_hits[0]["section"] == "Refund timelines"


def test_search_before_index_raises(temp_docs):
    with pytest.raises(RuntimeError, match="Vector DB is empty"):
        vector_store.search("anything")


def test_build_index_without_docs_raises(tmp_path, monkeypatch):
    empty = tmp_path / "empty_docs"
    empty.mkdir()
    monkeypatch.setattr(vector_store, "DOCS_DIR", empty)
    with pytest.raises(RuntimeError, match="No documents found"):
        vector_store.build_index()


def test_split_text_keeps_short_text_whole():
    assert vector_store._split_text("One sentence. Two sentences.") == ["One sentence. Two sentences."]


def test_split_text_splits_long_text_on_sentences():
    sentence = "This is a test sentence with some words in it."
    text = " ".join([sentence] * 30)
    chunks = vector_store._split_text(text)
    assert len(chunks) > 1
    assert all(len(c) <= vector_store.CHUNK_SIZE + vector_store.CHUNK_OVERLAP + len(sentence) for c in chunks)
    assert chunks[0].startswith("This is a test sentence")
    assert text.endswith(chunks[-1][-len(sentence):])
