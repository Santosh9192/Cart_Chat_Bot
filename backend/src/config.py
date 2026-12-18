"""Project paths and settings."""
from pathlib import Path
import os

from dotenv import load_dotenv

# Layout: <project>/backend/src/config.py and <project>/frontend/
ROOT = Path(__file__).resolve().parent.parent
PROJECT_ROOT = ROOT.parent
# Load backend/.env, then a root .env as a fallback.
load_dotenv(ROOT / ".env")
load_dotenv(PROJECT_ROOT / ".env")

DATA_DIR = ROOT / "data"
DOCS_DIR = DATA_DIR / "docs"
TICKETS_CSV = DATA_DIR / "tickets.csv"
TEST_CSV = DATA_DIR / "test_tickets.csv"
ORDERS_CSV = DATA_DIR / "orders.csv"
DB_PATH = Path(os.getenv("DB_PATH", str(DATA_DIR / "tickets.db")))
MODELS_DIR = ROOT / "models"
VECTOR_DB_DIR = ROOT / "vector_db"

CATEGORIES = ["billing", "technical", "account", "shipping", "returns", "general"]
PRIORITIES = ["low", "medium", "high", "urgent"]

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

# Ollama local LLM server.
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
OLLAMA_TIMEOUT = int(os.getenv("OLLAMA_TIMEOUT", "180"))

# Web app and login settings.
SECRET_KEY = os.getenv("SECRET_KEY", "dev-insecure-secret-change-me")
TOKEN_EXPIRE_MINUTES = int(os.getenv("TOKEN_EXPIRE_MINUTES", "720"))
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@brightcart.local")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
ADMIN_NAME = os.getenv("ADMIN_NAME", "Admin")
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if origin.strip()
]
# Email (optional): send approved replies to the customer when SMTP is set.
SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM = os.getenv("SMTP_FROM", "support@brightcart.local")
SMTP_STARTTLS = os.getenv("SMTP_STARTTLS", "true").lower() != "false"

# Login rate limit: max failed attempts per email + IP in the time window.
LOGIN_MAX_ATTEMPTS = int(os.getenv("LOGIN_MAX_ATTEMPTS", "10"))
LOGIN_WINDOW_SECONDS = int(os.getenv("LOGIN_WINDOW_SECONDS", "300"))

# Public ticket form rate limit: max tickets per IP in the time window.
PUBLIC_MAX_TICKETS = int(os.getenv("PUBLIC_MAX_TICKETS", "5"))
PUBLIC_WINDOW_SECONDS = int(os.getenv("PUBLIC_WINDOW_SECONDS", "600"))

FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"

# Guard thresholds. Raise them to send more tickets to a human.
MIN_CATEGORY_CONFIDENCE = float(os.getenv("MIN_CATEGORY_CONFIDENCE", "0.30"))
MIN_RETRIEVAL_SIMILARITY = float(os.getenv("MIN_RETRIEVAL_SIMILARITY", "0.30"))
MIN_GROUNDING_OVERLAP = float(os.getenv("MIN_GROUNDING_OVERLAP", "0.25"))
TOP_K = int(os.getenv("TOP_K", "4"))
