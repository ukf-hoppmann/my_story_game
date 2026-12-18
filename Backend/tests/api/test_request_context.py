"""Jede HTTP-Anfrage bekommt eine ``request_id`` als Log-Kontext."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from story_game.api.request_context import RequestContextMiddleware
from story_game.utils.logging import log_context


def _app() -> FastAPI:
    app = FastAPI()
    app.add_middleware(RequestContextMiddleware)

    @app.get("/ids")
    def ids() -> dict[str, object]:
        return log_context.current()

    return app


def test_each_request_gets_its_own_request_id() -> None:
    with TestClient(_app()) as client:
        first = client.get("/ids").json()
        second = client.get("/ids").json()

    assert first["request_id"] and second["request_id"]
    assert first["request_id"] != second["request_id"]


def test_request_id_does_not_leak_past_the_request() -> None:
    with TestClient(_app()) as client:
        client.get("/ids")

    assert "request_id" not in log_context.current()


def test_create_app_installs_the_middleware() -> None:
    from tests.api.test_api import MemoryGameStore, build_dependencies, dev_identity_app

    app = dev_identity_app(build_dependencies(MemoryGameStore()))

    assert any(m.cls is RequestContextMiddleware for m in app.user_middleware)
