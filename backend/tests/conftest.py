"""Shared test fixtures. Tests use a temporary SQLite database."""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

_TMP_DIR = tempfile.mkdtemp(prefix="brightcart_test_")
os.environ["DB_PATH"] = str(Path(_TMP_DIR) / "tickets.db")
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-tests-only-0123456789")
os.environ.setdefault("ADMIN_EMAIL", "admin@test.local")
os.environ.setdefault("ADMIN_PASSWORD", "test-admin-pass")

import pytest
from sqlalchemy import delete

from src import store
from src.ratelimit import login_limiter, public_limiter


@pytest.fixture(autouse=True)
def clean_db():
    with store.SessionLocal() as session:
        session.execute(delete(store.Ticket))
        session.execute(delete(store.AuditLog))
        session.execute(delete(store.User))
        session.execute(delete(store.Order))
        session.commit()
    login_limiter.reset()
    public_limiter.reset()
    yield
