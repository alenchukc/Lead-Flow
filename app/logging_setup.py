"""Logging that never prints secrets."""

import logging
import re

# Telegram puts the bot token in the URL path: https://api.telegram.org/bot<id>:<secret>/...
_BOT_TOKEN_RE = re.compile(r"bot(\d+):[\w-]+")


def mask_secrets(text: str) -> str:
    return _BOT_TOKEN_RE.sub(r"bot\1:***", text)


def setup_logging(level: int = logging.INFO) -> None:
    logging.basicConfig(level=level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    # httpx logs every request URL at INFO, and the Telegram URL contains the bot token
    for noisy in ("httpx", "httpcore", "openai"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
