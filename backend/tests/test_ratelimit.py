"""Tests for the in-memory login rate limiter."""
from src import ratelimit


def test_allows_up_to_limit_then_blocks():
    limiter = ratelimit.RateLimiter(max_attempts=3, window_seconds=60)
    assert limiter.allow("a|ip") is True
    assert limiter.allow("a|ip") is True
    assert limiter.allow("a|ip") is True
    assert limiter.allow("a|ip") is False
    assert limiter.allow("b|ip") is True


def test_reset_clears_attempts():
    limiter = ratelimit.RateLimiter(max_attempts=2, window_seconds=60)
    assert limiter.allow("key") is True
    assert limiter.allow("key") is True
    assert limiter.allow("key") is False
    limiter.reset("key")
    assert limiter.allow("key") is True
    limiter.reset()
    assert limiter.allow("key") is True


def test_window_expires_old_attempts(monkeypatch):
    now = [100.0]
    monkeypatch.setattr(ratelimit.time, "monotonic", lambda: now[0])
    limiter = ratelimit.RateLimiter(max_attempts=1, window_seconds=10)
    assert limiter.allow("key") is True
    assert limiter.allow("key") is False
    now[0] += 11
    assert limiter.allow("key") is True
