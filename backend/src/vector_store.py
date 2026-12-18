"""Chroma vector database for BrightCart policy documents (Markdown and PDF)."""
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

import chromadb

from src.config import DOCS_DIR, VECTOR_DB_DIR
from src.embeddings import embed_text, embed_texts

COLLECTION = "brightcart_docs"
CHUNK_SIZE = 450
CHUNK_OVERLAP = 80
SUPPORTED_SUFFIXES = {".md", ".pdf"}


def _split_text(text: str) -> list[str]:
    """Split long text on sentence boundaries into chunks."""
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    chunks, current = [], ""
    for sent in sentences:
        if len(current) + len(sent) + 1 <= CHUNK_SIZE:
            current = f"{current} {sent}".strip()
        else:
            if current:
                chunks.append(current)
            tail = current[-CHUNK_OVERLAP:] if current else ""
            current = f"{tail} {sent}".strip()
    if current:
        chunks.append(current)
    return chunks


def _load_markdown(path: Path) -> list[dict]:
    """Read a markdown doc and split it by `## Heading` sections."""
    raw = path.read_text(encoding="utf-8-sig")
    lines = raw.splitlines()
    doc_title = lines[0].lstrip("# ").strip() if lines else path.stem
    sections = re.split(r"(?m)^##\s+", raw)
    if len(sections) == 1:
        sections = [raw]  # no headings: keep the whole file as one section
    chunks = []
    for section in sections[1:]:
        section_lines = section.strip().splitlines()
        heading = section_lines[0].strip() if section_lines else doc_title
        body = "\n".join(section_lines[1:]).strip()
        full = f"{doc_title} - {heading}\n{body}".strip()
        for i, piece in enumerate(_split_text(full)):
            chunks.append({
                "text": piece,
                "source": path.name,
                "title": doc_title,
                "section": heading,
                "chunk_index": i,
            })
    return chunks


def _load_pdf(path: Path) -> list[dict]:
    """Read a PDF with PyMuPDF and split each page into chunks."""
    import pymupdf

    title = path.stem.replace("_", " ").replace("-", " ").strip().title()
    chunks = []
    with pymupdf.open(path) as doc:
        for page_no, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            if not text:
                continue
            section = f"Page {page_no}"
            full = f"{title} - {section}\n{text}"
            for i, piece in enumerate(_split_text(full)):
                chunks.append({
                    "text": piece,
                    "source": path.name,
                    "title": title,
                    "section": section,
                    "chunk_index": i,
                })
    return chunks


def load_chunks() -> list[dict]:
    """Read all supported docs from DOCS_DIR and split them into chunks."""
    chunks = []
    for path in sorted(DOCS_DIR.iterdir()):
        suffix = path.suffix.lower()
        if not path.is_file() or suffix not in SUPPORTED_SUFFIXES:
            continue
        if suffix == ".md":
            chunks.extend(_load_markdown(path))
        else:
            chunks.extend(_load_pdf(path))
    return chunks


@lru_cache(maxsize=1)
def _client():
    VECTOR_DB_DIR.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(VECTOR_DB_DIR))


def build_index() -> int:
    """Create (or rebuild) the Chroma collection from DOCS_DIR."""
    chunks = load_chunks()
    if not chunks:
        raise RuntimeError(f"No documents found in {DOCS_DIR}")
    client = _client()
    try:
        client.delete_collection(COLLECTION)
    except Exception:
        pass
    collection = client.create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})
    embeddings = embed_texts([c["text"] for c in chunks])
    collection.add(
        ids=[f"{c['source']}#{c['section']}#{c['chunk_index']}" for c in chunks],
        documents=[c["text"] for c in chunks],
        embeddings=embeddings,
        metadatas=[{"source": c["source"], "title": c["title"], "section": c["section"]} for c in chunks],
    )
    _collection.cache_clear()
    return len(chunks)


@lru_cache(maxsize=1)
def _collection():
    client = _client()
    try:
        return client.get_collection(COLLECTION)
    except Exception as exc:
        raise RuntimeError("Vector DB is empty. Run: python -m src.vector_store") from exc


def clear_index() -> None:
    """Delete the Chroma collection (used when no documents remain)."""
    try:
        _client().delete_collection(COLLECTION)
    except Exception:
        pass
    _collection.cache_clear()


def collection_count() -> int:
    return _collection().count()


def chunk_counts() -> dict[str, int]:
    """Number of indexed chunks for each source file name."""
    try:
        data = _collection().get(include=["metadatas"])
    except Exception:
        return {}
    return dict(Counter((m or {}).get("source", "") for m in data.get("metadatas", [])))


def search(query: str, k: int = 4) -> list[dict]:
    """Return top-k most similar chunks with cosine similarity in [0, 1]."""
    result = _collection().query(query_embeddings=[embed_text(query)], n_results=k)
    hits = []
    docs = result["documents"][0]
    metas = result["metadatas"][0]
    dists = result["distances"][0]
    for text, meta, dist in zip(docs, metas, dists):
        title = meta.get("title", "")
        section = meta.get("section", "")
        hits.append({
            "text": text,
            "source": meta.get("source", ""),
            "title": title,
            "section": section,
            "citation": f"{title} - {section}" if title else section,
            "similarity": round(max(0.0, 1.0 - float(dist)), 4),
        })
    return hits


if __name__ == "__main__":
    n = build_index()
    print(f"Indexed {n} chunks into {VECTOR_DB_DIR}")
    for hit in search("How long do refunds take?", k=3):
        print(hit["similarity"], hit["citation"])
