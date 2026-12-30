"""Keeps the login's one-time code out of the access log of the web server."""

from __future__ import annotations

import logging

from story_game.api.routers.authentication import CALLBACK_PATH


class HideLoginAnswer(logging.Filter):
    """uvicorn logs ``(client, method, path with query, HTTP version, status)``."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.args, tuple) and len(record.args) == 5:
            path = str(record.args[2])
            if path.startswith(f"{CALLBACK_PATH}?"):
                record.args = (*record.args[:2], CALLBACK_PATH, *record.args[3:])
        return True


def hide_login_answer_in_access_log() -> None:
    logger = logging.getLogger("uvicorn.access")
    if not any(isinstance(known, HideLoginAnswer) for known in logger.filters):
        logger.addFilter(HideLoginAnswer())


__all__ = ["HideLoginAnswer", "hide_login_answer_in_access_log"]
