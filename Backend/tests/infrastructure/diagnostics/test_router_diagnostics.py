from __future__ import annotations

import pytest

from story_game.application.diagnostics import Ident, ProposalRejected, RefShape
from story_game.infrastructure.diagnostics import RouterDiagnosticsLog
from story_game.utils.logging.router import LogChannel, LogRouter
from story_game.utils.logging.sinks import MemorySink


def _setup() -> tuple[RouterDiagnosticsLog, dict[str, MemorySink]]:
    sinks = {c.value: MemorySink() for c in LogChannel}
    router = LogRouter({LogChannel(k): [v] for k, v in sinks.items()}, "debug")
    return RouterDiagnosticsLog(router), sinks


def test_record_goes_to_the_operational_channel() -> None:
    log, sinks = _setup()

    log.record(ProposalRejected(reason="x", area="links", ref_shape=RefShape.OTHER))

    (entry,) = sinks["operational"].entries
    assert entry["event"] == "proposal_rejected"
    assert entry["level"] == "warning"
    assert entry["ref_shape"] == "other"
    assert sinks["analysis"].entries == sinks["content"].entries == []


def test_trace_goes_to_the_analysis_channel_with_safe_values() -> None:
    log, sinks = _setup()

    log.trace("step.one", count=2, kind=Ident("story"))

    (entry,) = sinks["analysis"].entries
    assert (entry["event"], entry["count"], entry["kind"]) == ("step.one", 2, "story")


def test_trace_rejects_text() -> None:
    log, sinks = _setup()

    with pytest.raises(TypeError):
        log.trace("step.one", text="Prosa")

    assert sinks["analysis"].entries == []


def test_content_carries_the_content_id_that_trace_can_reference() -> None:
    log, sinks = _setup()

    ref = log.content("story.prose", text="Es war einmal")
    log.trace("story.done", content=ref)

    (content,) = sinks["content"].entries
    (trace,) = sinks["analysis"].entries
    assert content["content_id"] == ref.content_id
    assert content["text"] == "Es war einmal"
    assert trace["content"] == ref.content_id
    assert "Es war einmal" not in str(trace)


def test_without_content_sink_the_text_is_dropped_but_the_ref_exists() -> None:
    router = LogRouter({LogChannel.OPERATIONAL: [MemorySink()]}, "debug")
    log = RouterDiagnosticsLog(router)

    ref = log.content("k", text="geheim")

    assert ref.content_id
