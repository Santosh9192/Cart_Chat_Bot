"""Tests for the admin order upload and policy document upload pages."""
import pytest
from fastapi.testclient import TestClient

from src import api, auth, store
from src.config import ADMIN_EMAIL, ADMIN_PASSWORD


def _login(email: str, password: str) -> TestClient:
    client = TestClient(api.app)
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200
    client.headers.update({"Authorization": f"Bearer {resp.json()['access_token']}"})
    return client


@pytest.fixture()
def admin_client():
    store.create_user(ADMIN_EMAIL, "Admin", auth.hash_password(ADMIN_PASSWORD), role="admin")
    return _login(ADMIN_EMAIL, ADMIN_PASSWORD)


@pytest.fixture()
def agent_client():
    email = "agent@test.local"
    store.create_user(email, "Agent", auth.hash_password("agent-pass-123"), role="agent")
    return _login(email, "agent-pass-123")


def test_admin_lists_and_uploads_orders(admin_client):
    store.upsert_order(
        {
            "order_id": "BC-9001",
            "customer_email": "old@example.com",
            "status": "paid",
        }
    )
    csv_text = (
        "order_id,customer_email,customer_name,status,items,total,placed_at,shipped_at,delivered_at\n"
        "bc-2001,Test@Example.com,Test User,shipped,Keyboard x1,49.99,2026-12-01,2026-12-02,\n"
        "BC-2002,second@example.com,Second User,delivered,Mouse x1,19.99,2026-11-20,2026-11-21,2026-11-24\n"
    )
    resp = admin_client.post(
        "/api/admin/orders/upload",
        files={"file": ("orders.csv", csv_text.encode(), "text/csv")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["imported"] == 2
    assert body["total"] == 2
    assert body["filename"] == "orders.csv"

    # The upload replaces the old list, and verification uses the new records.
    listing = admin_client.get("/api/admin/orders").json()
    assert [o["order_id"] for o in listing["items"]] == ["BC-2001", "BC-2002"]
    assert listing["total"] == 2
    assert store.check_order("bc-2001", "test@example.com")["verified"] is True
    assert store.check_order("BC-2001", "wrong@example.com")["verified"] is False
    assert store.check_order("BC-9001", "old@example.com")["verified"] is False
    assert store.check_order("BC-2001", "test@example.com")["order"]["status"] == "shipped"
    assert store.list_audit()[0]["action"] == "orders.uploaded"


def test_orders_upload_merge_keeps_existing_orders(admin_client):
    store.upsert_order({"order_id": "BC-1001", "customer_email": "keep@example.com", "status": "paid"})
    store.upsert_order({"order_id": "BC-1002", "customer_email": "old@example.com", "status": "paid"})
    csv_text = "order_id,customer_email,status\nBC-1002,new@example.com,shipped\nBC-1003,new3@example.com,delivered\n"
    resp = admin_client.post(
        "/api/admin/orders/upload",
        files={"file": ("orders.csv", csv_text.encode(), "text/csv")},
        data={"mode": "merge"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["mode"] == "merge"
    assert body["imported"] == 2
    assert body["total"] == 3
    assert store.check_order("BC-1001", "keep@example.com")["verified"] is True
    assert store.check_order("BC-1002", "new@example.com")["verified"] is True
    assert store.check_order("BC-1002", "old@example.com")["verified"] is False
    assert store.check_order("BC-1003", "new3@example.com")["verified"] is True


def test_orders_upload_rejects_unknown_mode(admin_client):
    resp = admin_client.post(
        "/api/admin/orders/upload",
        files={"file": ("orders.csv", b"order_id,customer_email\nBC-1,a@b.com\n", "text/csv")},
        data={"mode": "wrong"},
    )
    assert resp.status_code == 422


def test_admin_deletes_one_order(admin_client):
    store.upsert_order({"order_id": "BC-4001", "customer_email": "one@example.com"})
    store.upsert_order({"order_id": "BC-4002", "customer_email": "two@example.com"})
    resp = admin_client.delete("/api/admin/orders/bc-4001")
    assert resp.status_code == 200
    assert resp.json() == {"deleted": "BC-4001", "total": 1}
    assert store.check_order("BC-4001", "one@example.com")["verified"] is False
    assert store.check_order("BC-4002", "two@example.com")["verified"] is True
    assert admin_client.delete("/api/admin/orders/BC-4001").status_code == 404
    assert store.list_audit()[0]["action"] == "order.deleted"


def test_orders_upload_keeps_last_row_for_duplicate_order_id(admin_client):
    csv_text = (
        "order_id,customer_email,status\n"
        "BC-3001,first@example.com,paid\n"
        "BC-3001,second@example.com,shipped\n"
    )
    resp = admin_client.post(
        "/api/admin/orders/upload",
        files={"file": ("orders.csv", csv_text.encode(), "text/csv")},
    )
    assert resp.status_code == 200
    assert resp.json()["imported"] == 1
    assert store.check_order("BC-3001", "second@example.com")["verified"] is True
    assert store.check_order("BC-3001", "first@example.com")["verified"] is False


def test_orders_upload_rejects_bad_files(admin_client):
    def upload(name, content):
        return admin_client.post(
            "/api/admin/orders/upload", files={"file": (name, content.encode(), "text/csv")}
        )

    assert upload("orders.xlsx", "a,b").status_code == 422
    missing = upload("orders.csv", "order_id,status\nBC-1,paid\n")
    assert missing.status_code == 422
    assert "customer_email" in missing.json()["detail"]
    bad_email = upload("orders.csv", "order_id,customer_email\nBC-1,not-an-email\n")
    assert bad_email.status_code == 422
    assert "not a valid email" in bad_email.json()["detail"]
    empty = upload("orders.csv", "order_id,customer_email\n")
    assert empty.status_code == 422
    # A failed upload does not remove the current orders.
    store.upsert_order({"order_id": "BC-1", "customer_email": "keep@example.com"})
    upload("orders.csv", "order_id,customer_email\nBC-2,new@example.com\n")
    assert store.check_order("BC-1", "keep@example.com")["verified"] is False
    assert store.check_order("BC-2", "new@example.com")["verified"] is True


def test_admin_data_needs_admin(agent_client):
    assert agent_client.get("/api/admin/orders").status_code == 403
    assert agent_client.get("/api/admin/docs").status_code == 403
    resp = agent_client.post(
        "/api/admin/orders/upload",
        files={"file": ("orders.csv", b"order_id,customer_email\n", "text/csv")},
    )
    assert resp.status_code == 403
    resp = agent_client.post(
        "/api/admin/docs/upload",
        files=[("files", ("guide.md", b"# Guide\n## Returns\nText.", "text/markdown"))],
    )
    assert resp.status_code == 403
    assert agent_client.delete("/api/admin/docs/guide.md").status_code == 403
    assert agent_client.delete("/api/admin/orders/BC-1").status_code == 403
    assert agent_client.post("/api/admin/docs/reindex").status_code == 403


def test_upload_docs_saves_files_and_rebuilds_index(admin_client, monkeypatch, tmp_path):
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    rebuilds = []

    def fake_build_index():
        rebuilds.append(True)
        return 14

    monkeypatch.setattr(api, "DOCS_DIR", docs_dir)
    monkeypatch.setattr(api.vector_store, "build_index", fake_build_index)
    monkeypatch.setattr(api.vector_store, "collection_count", lambda: 14)

    md = b"# Returns Policy\n## Refunds\nRefunds take 5 days.\n"
    pdf = b"%PDF-1.4 fake pdf bytes"
    resp = admin_client.post(
        "/api/admin/docs/upload",
        files=[
            ("files", ("returns.md", md, "text/markdown")),
            ("files", ("shipping policy (2026).pdf", pdf, "application/pdf")),
        ],
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["uploaded"] == ["returns.md", "shipping policy (2026).pdf"]
    assert body["chunks"] == 14
    assert rebuilds == [True]
    assert (docs_dir / "returns.md").read_bytes() == md
    assert (docs_dir / "shipping policy (2026).pdf").read_bytes() == pdf

    listing = admin_client.get("/api/admin/docs").json()
    assert [d["name"] for d in listing["items"]] == ["returns.md", "shipping policy (2026).pdf"]
    assert listing["total"] == 2
    assert listing["indexed_chunks"] == 14
    assert listing["items"][0]["type"] == "md"
    assert listing["items"][0]["chunks"] == 0
    assert store.list_audit()[0]["action"] == "docs.uploaded"


def test_upload_docs_rejects_bad_files(admin_client, monkeypatch, tmp_path):
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    monkeypatch.setattr(api, "DOCS_DIR", docs_dir)
    monkeypatch.setattr(api.vector_store, "build_index", lambda: 5)

    def upload(name, content):
        return admin_client.post(
            "/api/admin/docs/upload",
            files=[("files", (name, content, "application/octet-stream"))],
        )

    assert upload("notes.txt", b"hello").status_code == 422
    assert upload("empty.md", b"   ").status_code == 422
    assert upload("big.md", b"x" * (api.MAX_UPLOAD_BYTES + 1)).status_code == 422
    # Nothing was saved by the failed uploads.
    assert list(docs_dir.iterdir()) == []


def test_admin_deletes_doc_and_rebuilds_or_clears_index(admin_client, monkeypatch, tmp_path):
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    (docs_dir / "keep.md").write_text("# Keep\n## Help\nText.", encoding="utf-8")
    (docs_dir / "drop.md").write_text("# Drop\n## Help\nText.", encoding="utf-8")
    calls = {"build": 0, "clear": 0}

    def fake_build():
        calls["build"] += 1
        return 9

    def fake_clear():
        calls["clear"] += 1

    monkeypatch.setattr(api, "DOCS_DIR", docs_dir)
    monkeypatch.setattr(api.vector_store, "build_index", fake_build)
    monkeypatch.setattr(api.vector_store, "clear_index", fake_clear)
    monkeypatch.setattr(api.vector_store, "collection_count", lambda: 9)
    monkeypatch.setattr(api.vector_store, "chunk_counts", lambda: {"keep.md": 9, "drop.md": 4})

    listing = admin_client.get("/api/admin/docs").json()
    assert {d["name"]: d["chunks"] for d in listing["items"]} == {"drop.md": 4, "keep.md": 9}

    resp = admin_client.delete("/api/admin/docs/drop.md")
    assert resp.status_code == 200
    assert resp.json()["deleted"] == "drop.md"
    assert resp.json()["chunks"] == 9
    assert not (docs_dir / "drop.md").exists()
    assert (docs_dir / "keep.md").exists()
    assert calls["build"] == 1

    # Deleting the last document clears the index instead of failing.
    resp = admin_client.delete("/api/admin/docs/keep.md")
    assert resp.status_code == 200
    assert resp.json()["chunks"] == 0
    assert resp.json()["total"] == 0
    assert calls["clear"] == 1

    assert admin_client.delete("/api/admin/docs/missing.md").status_code == 404
    assert admin_client.delete("/api/admin/docs/notes.txt").status_code == 422
    actions = [e["action"] for e in store.list_audit()]
    assert actions.count("docs.deleted") == 2


def test_admin_rebuilds_index(admin_client, monkeypatch, tmp_path):
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    (docs_dir / "guide.md").write_text("# Guide\n## Help\nText.", encoding="utf-8")
    monkeypatch.setattr(api, "DOCS_DIR", docs_dir)
    monkeypatch.setattr(api.vector_store, "build_index", lambda: 7)
    monkeypatch.setattr(api.vector_store, "collection_count", lambda: 7)
    resp = admin_client.post("/api/admin/docs/reindex")
    assert resp.status_code == 200
    assert resp.json() == {"chunks": 7, "indexed_chunks": 7, "total": 1}
    assert store.list_audit()[0]["action"] == "docs.reindexed"


def test_upload_docs_reports_index_failure(admin_client, monkeypatch, tmp_path):
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    monkeypatch.setattr(api, "DOCS_DIR", docs_dir)

    def broken_index():
        raise RuntimeError("embedding model missing")

    monkeypatch.setattr(api.vector_store, "build_index", broken_index)
    resp = admin_client.post(
        "/api/admin/docs/upload",
        files=[("files", ("guide.md", b"# Guide\n## Help\nText.", "text/markdown"))],
    )
    assert resp.status_code == 500
    assert "search index rebuild failed" in resp.json()["detail"]
    assert (docs_dir / "guide.md").is_file()


def test_upload_orders_needs_a_file(admin_client):
    assert admin_client.post("/api/admin/orders/upload").status_code == 422
    assert admin_client.post("/api/admin/docs/upload").status_code == 422
