from __future__ import annotations

import threading

from story_game.infrastructure.logging import log_context


def test_empty_by_default() -> None:
    assert log_context.current() == {}


def test_bind_sets_and_resets() -> None:
    with log_context.bind(request_id="r1"):
        assert log_context.current() == {"request_id": "r1"}
    assert log_context.current() == {}


def test_nested_binds_merge_and_restore() -> None:
    with log_context.bind(request_id="r1"):
        with log_context.bind(run_id="u1", request_id="r2"):
            assert log_context.current() == {"request_id": "r2", "run_id": "u1"}
        assert log_context.current() == {"request_id": "r1"}


def test_none_does_not_bind() -> None:
    with log_context.bind(request_id="r1"):
        with log_context.bind(request_id=None):
            assert log_context.current() == {"request_id": "r1"}


def test_current_returns_copy() -> None:
    with log_context.bind(a="1"):
        log_context.current()["a"] = "x"
        assert log_context.current() == {"a": "1"}


def test_threads_do_not_share_context() -> None:
    seen: dict[str, object] = {}

    def worker() -> None:
        seen["before"] = log_context.current()
        with log_context.bind(run_id="t"):
            seen["inside"] = log_context.current()

    with log_context.bind(request_id="main"):
        thread = threading.Thread(target=worker)
        thread.start()
        thread.join()
        assert log_context.current() == {"request_id": "main"}

    assert seen["before"] == {}
    assert seen["inside"] == {"run_id": "t"}
