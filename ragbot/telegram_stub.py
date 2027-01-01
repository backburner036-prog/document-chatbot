"""Telegram adapter STUB.

Reads the token from the TELEGRAM_BOT_TOKEN environment variable only.
This stub never polls Telegram and never sends messages; wiring it to the
real Bot API is a client-deployment step, done with the client's own token.
"""
from __future__ import annotations

import os

from .core import Index


def get_token() -> str | None:
    return os.environ.get("TELEGRAM_BOT_TOKEN") or None


def handle_update(update: dict, index: Index) -> dict | None:
    """Turn a Telegram update dict into a reply payload (not sent)."""
    message = update.get("message") or {}
    text = (message.get("text") or "").strip()
    chat_id = (message.get("chat") or {}).get("id")
    if not text or chat_id is None:
        return None
    result = index.ask(text)
    return {"chat_id": chat_id, "text": result["answer"]}


def main() -> None:
    if not get_token():
        print("TELEGRAM_BOT_TOKEN is not set; stub only, nothing started.")
    else:
        print("Token found in env. Stub only: polling is intentionally not "
              "started in the MVP; see README upgrade path.")


if __name__ == "__main__":
    main()
