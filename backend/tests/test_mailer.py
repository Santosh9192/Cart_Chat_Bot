"""Tests for the optional SMTP reply sender."""
import smtplib
import pytest

from src import mailer


class FakeSMTP:
    def __init__(self, host, port, timeout=None):
        FakeSMTP.calls.append(("connect", host, port, timeout))
        self.calls = FakeSMTP.calls
        self.started_tls = False
        self.login_args = None
        self.message = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def starttls(self):
        self.started_tls = True
        self.calls.append(("starttls",))

    def login(self, user, password):
        self.login_args = (user, password)
        self.calls.append(("login", user))

    def send_message(self, message):
        self.message = message
        FakeSMTP.sent = message
        self.calls.append(("send", message["To"], message["Subject"]))

    calls = []
    sent = None


def test_send_reply_when_not_configured(monkeypatch):
    monkeypatch.setattr(mailer.config, "SMTP_HOST", "")
    assert mailer.is_configured() is False
    with pytest.raises(mailer.MailError):
        mailer.send_reply("customer@example.com", "Late order", "Your order is on the way.")


def test_send_reply_uses_smtp_settings(monkeypatch):
    FakeSMTP.calls = []
    FakeSMTP.sent = None
    monkeypatch.setattr(mailer.config, "SMTP_HOST", "smtp.example.com")
    monkeypatch.setattr(mailer.config, "SMTP_PORT", 587)
    monkeypatch.setattr(mailer.config, "SMTP_USER", "mailer@example.com")
    monkeypatch.setattr(mailer.config, "SMTP_PASSWORD", "secret")
    monkeypatch.setattr(mailer.config, "SMTP_FROM", "support@example.com")
    monkeypatch.setattr(mailer.config, "SMTP_STARTTLS", True)
    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)

    assert mailer.is_configured() is True
    assert mailer.send_reply("customer@example.com", "Late order", "Your order is on the way.") is True
    assert ("connect", "smtp.example.com", 587, 15) in FakeSMTP.calls
    assert ("starttls",) in FakeSMTP.calls
    assert ("login", "mailer@example.com") in FakeSMTP.calls
    msg = FakeSMTP.sent
    assert msg["From"] == "support@example.com"
    assert msg["To"] == "customer@example.com"
    assert msg["Subject"] == "Re: Late order"
    assert "Your order is on the way." in msg.get_content()


def test_send_reply_turns_smtp_error_into_mail_error(monkeypatch):
    class BrokenSMTP:
        def __init__(self, *args, **kwargs):
            raise OSError("connection refused")

    monkeypatch.setattr(mailer.config, "SMTP_HOST", "smtp.example.com")
    monkeypatch.setattr(smtplib, "SMTP", BrokenSMTP)
    with pytest.raises(mailer.MailError) as err:
        mailer.send_reply("customer@example.com", "Hi", "Body")
    assert "connection refused" in str(err.value)
