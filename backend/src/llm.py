"""LLM client for Ollama (Qwen2.5 3B)."""
import requests

from src.config import OLLAMA_BASE_URL, OLLAMA_MODEL, OLLAMA_TIMEOUT


class LLMError(RuntimeError):
    """Raised when the Ollama server is unreachable or returns an empty reply."""


def chat(messages: list[dict], max_new_tokens: int = 220) -> str:
    """Send chat messages to Ollama and return the reply text."""
    payload = {
        "model": OLLAMA_MODEL,
        "messages": messages,
        "stream": False,
        "options": {"temperature": 0.2, "num_predict": max_new_tokens},
    }
    try:
        resp = requests.post(f"{OLLAMA_BASE_URL}/api/chat", json=payload, timeout=OLLAMA_TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
    except (requests.RequestException, ValueError) as exc:
        raise LLMError(f"Cannot reach Ollama at {OLLAMA_BASE_URL}: {exc}") from exc

    content = (data.get("message") or {}).get("content", "").strip()
    if not content:
        raise LLMError("Ollama returned an empty reply")
    return content


def is_available(timeout: float = 3.0) -> bool:
    """Return True if Ollama is running and the configured model is installed."""
    try:
        resp = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=timeout)
        resp.raise_for_status()
        names = {m.get("name") for m in resp.json().get("models", [])}
        names |= {m.get("model") for m in resp.json().get("models", [])}
        return OLLAMA_MODEL in names
    except (requests.RequestException, ValueError):
        return False


def active_provider() -> str:
    return f"Ollama ({OLLAMA_MODEL})"
