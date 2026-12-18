"""Unit tests for the Ollama LLM client."""
import pytest
import requests

from src import llm


class FakeResponse:
    def __init__(self, payload=None, status_code=200):
        self._payload = payload or {}
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")

    def json(self):
        return self._payload


def test_chat_sends_messages_and_returns_content(monkeypatch):
    captured = {}

    def fake_post(url, json=None, timeout=None):
        captured["url"] = url
        captured["json"] = json
        captured["timeout"] = timeout
        return FakeResponse({"message": {"role": "assistant", "content": "  Hello there  "}})

    monkeypatch.setattr(llm.requests, "post", fake_post)
    messages = [{"role": "user", "content": "Hi"}]
    assert llm.chat(messages, max_new_tokens=64) == "Hello there"
    assert captured["url"] == f"{llm.OLLAMA_BASE_URL}/api/chat"
    assert captured["json"]["model"] == llm.OLLAMA_MODEL
    assert captured["json"]["messages"] == messages
    assert captured["json"]["stream"] is False
    assert captured["json"]["options"]["num_predict"] == 64
    assert captured["timeout"] == llm.OLLAMA_TIMEOUT


def test_chat_connection_error_raises_llm_error(monkeypatch):
    def fail(*args, **kwargs):
        raise requests.ConnectionError("connection refused")

    monkeypatch.setattr(llm.requests, "post", fail)
    with pytest.raises(llm.LLMError, match="Cannot reach Ollama"):
        llm.chat([{"role": "user", "content": "Hi"}])


def test_chat_http_error_raises_llm_error(monkeypatch):
    monkeypatch.setattr(llm.requests, "post", lambda *a, **k: FakeResponse(status_code=500))
    with pytest.raises(llm.LLMError):
        llm.chat([{"role": "user", "content": "Hi"}])


def test_chat_empty_content_raises_llm_error(monkeypatch):
    monkeypatch.setattr(llm.requests, "post", lambda *a, **k: FakeResponse({"message": {"content": "  "}}))
    with pytest.raises(llm.LLMError, match="empty reply"):
        llm.chat([{"role": "user", "content": "Hi"}])


def test_is_available_true_when_model_installed(monkeypatch):
    payload = {"models": [{"name": llm.OLLAMA_MODEL}, {"name": "other:1b"}]}
    monkeypatch.setattr(llm.requests, "get", lambda *a, **k: FakeResponse(payload))
    assert llm.is_available() is True


def test_is_available_false_when_model_missing(monkeypatch):
    monkeypatch.setattr(llm.requests, "get", lambda *a, **k: FakeResponse({"models": [{"name": "other:1b"}]}))
    assert llm.is_available() is False


def test_is_available_false_when_server_down(monkeypatch):
    def fail(*args, **kwargs):
        raise requests.ConnectionError("down")

    monkeypatch.setattr(llm.requests, "get", fail)
    assert llm.is_available() is False


def test_active_provider_mentions_model():
    assert llm.active_provider() == f"Ollama ({llm.OLLAMA_MODEL})"
