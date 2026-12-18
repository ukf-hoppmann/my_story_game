from __future__ import annotations

from datetime import UTC, datetime

from story_game.utils.logging import log_context
from story_game.utils.logging.router import LogChannel, LogLevel, LogRouter
from story_game.utils.logging.sinks import MemorySink

NOW = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)


def _router(min_level: str = "debug", **sinks: MemorySink) -> LogRouter:
    return LogRouter(
        {LogChannel(name): [sink] for name, sink in sinks.items()},
        min_level,
        clock=lambda: NOW,
    )


def test_entries_go_only_to_their_channel() -> None:
    ops, analysis = MemorySink(), MemorySink()
    router = _router(operational=ops, analysis=analysis)

    router.emit(LogChannel.OPERATIONAL, "a", LogLevel.INFO)
    router.emit(LogChannel.ANALYSIS, "b", LogLevel.DEBUG)

    assert [e["event"] for e in ops.entries] == ["a"]
    assert [e["event"] for e in analysis.entries] == ["b"]


def test_channel_without_sink_is_dropped() -> None:
    ops = MemorySink()
    router = _router(operational=ops)

    router.emit(LogChannel.CONTENT, "secret", LogLevel.ERROR, text="prose")

    assert ops.entries == []
    assert not router.has_sinks(LogChannel.CONTENT)


def test_entry_is_enriched() -> None:
    ops = MemorySink()
    router = _router(operational=ops)

    with log_context.bind(run_id="r1", request_id="q1"):
        router.emit(LogChannel.OPERATIONAL, "e", LogLevel.WARNING, k=1)

    assert ops.entries == [
        {
            "event": "e",
            "level": "warning",
            "timestamp": NOW.isoformat(),
            "run_id": "r1",
            "request_id": "q1",
            "k": 1,
        }
    ]


def test_level_filters_within_a_channel() -> None:
    ops = MemorySink()
    router = _router("warning", operational=ops)

    router.emit(LogChannel.OPERATIONAL, "info", LogLevel.INFO)
    router.emit(LogChannel.OPERATIONAL, "warn", LogLevel.WARNING)

    assert [e["event"] for e in ops.entries] == ["warn"]


def test_none_does_not_override_context_id() -> None:
    ops = MemorySink()
    router = _router(operational=ops)

    with log_context.bind(run_id="ctx"):
        router.emit(LogChannel.OPERATIONAL, "e", LogLevel.INFO, run_id=None)
        router.emit(LogChannel.OPERATIONAL, "e", LogLevel.INFO, run_id="own")

    assert [e["run_id"] for e in ops.entries] == ["ctx", "own"]


def test_every_sink_of_a_channel_receives_the_entry() -> None:
    first, second = MemorySink(), MemorySink()
    router = LogRouter({LogChannel.OPERATIONAL: [first, second]}, "info", clock=lambda: NOW)

    router.emit(LogChannel.OPERATIONAL, "e", LogLevel.INFO)

    assert len(first.entries) == len(second.entries) == 1
