"""How a session id becomes the key it is stored under."""

from __future__ import annotations

import hashlib


def session_key(session_id: str) -> str:
    """A plain hash is enough: the id is random and long, so it cannot be guessed."""
    return hashlib.sha256(session_id.encode("utf-8")).hexdigest()


__all__ = ["session_key"]
