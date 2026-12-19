import logging

import httpx

from app import notifier as notifier_module
from app.logging_setup import mask_secrets
from app.notifier import TelegramNotifier

TOKEN = "123456:SECRET-token_value"


def test_mask_secrets():
    assert mask_secrets(f"https://api.telegram.org/bot{TOKEN}/sendMessage") == \
        "https://api.telegram.org/bot123456:***/sendMessage"


def test_token_never_logged_on_errors(monkeypatch, caplog):
    def boom(url, **kwargs):
        raise httpx.ConnectError(f"failed to reach {url}")

    monkeypatch.setattr(notifier_module.httpx, "post", boom)
    with caplog.at_level(logging.DEBUG):
        assert TelegramNotifier(TOKEN, "-100123").send("hi") is False
    assert "SECRET" not in caplog.text and "bot123456:***" in caplog.text


def test_api_error_returns_false(monkeypatch, caplog):
    response = httpx.Response(400, json={"ok": False, "description": "Bad Request: chat not found"})
    monkeypatch.setattr(notifier_module.httpx, "post", lambda url, **kw: response)
    with caplog.at_level(logging.ERROR):
        assert TelegramNotifier(TOKEN, "42").send("hi") is False
    assert "chat not found" in caplog.text and "SECRET" not in caplog.text


def test_disabled_without_keys():
    assert TelegramNotifier("", "").send("hi") is False
