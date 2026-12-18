"""Bindet je HTTP-Anfrage eine neue ``request_id`` an den Log-Kontext.

So lassen sich Logzeilen ohne Run (Spielstart: Vorschlag, Initial-Extraktion)
einer Anfrage zuordnen. Hintergrund-Züge binden zusätzlich ``run_id`` und
``input_id`` (``background_turns.py``). Reine ASGI-Middleware, damit die
Kontextvariable auch in Threadpool-Endpunkten sichtbar ist.
"""

from __future__ import annotations

from uuid import uuid4

from starlette.types import ASGIApp, Receive, Scope, Send

from story_game.utils.logging import log_context


class RequestContextMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return
        with log_context.bind(request_id=uuid4().hex):
            await self._app(scope, receive, send)


__all__ = ["RequestContextMiddleware"]
