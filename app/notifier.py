"""Sends lead alerts to a Telegram chat."""

import logging
import ssl

import httpx

from .logging_setup import mask_secrets

log = logging.getLogger(__name__)

API_URL = "https://api.telegram.org/bot{token}/sendMessage"


def _ssl_context() -> ssl.SSLContext | bool:
    """Verify TLS against the OS trust store (works behind antivirus or corporate TLS inspection)."""
    try:
        import truststore
    except ImportError:
        return True  # httpx default: certifi bundle
    return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)


class TelegramNotifier:
    def __init__(self, bot_token: str, chat_id: str):
        self._token = bot_token.strip()
        self._chat_id = chat_id.strip()
        self._verify = _ssl_context()

    @property
    def enabled(self) -> bool:
        return bool(self._token and self._chat_id)

    def send(self, text: str) -> bool:
        if not self.enabled:
            log.info("Telegram not configured, alert skipped")
            return False
        try:
            response = httpx.post(
                API_URL.format(token=self._token),
                json={"chat_id": self._chat_id, "text": text[:4000]},
                timeout=15,
                verify=self._verify,
            )
        except httpx.HTTPError as e:
            # the exception text may contain the request URL, and with it the token
            log.error("Telegram alert failed: %s", mask_secrets(f"{type(e).__name__}: {e}"))
            return False
        if response.status_code != 200:
            try:
                description = response.json().get("description", "")
            except ValueError:
                description = response.text[:200]
            log.error("Telegram alert failed: %s %s", response.status_code, mask_secrets(description))
            return False
        return True
