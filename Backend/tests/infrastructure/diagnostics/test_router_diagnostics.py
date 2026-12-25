from __future__ import annotations

import dataclasses

import pytest

from story_game.application.diagnostics import (
    FrontendToolingError,
    Ident,
    ModelCallFailed,
    ProposalItemCleaned,
    ProposalItemDropped,
    ProposalOrigin,
    ProposalPartiallyApproved,
    ProposalRejected,
    RefShape,
    RevisionConflict,
    SummaryGenerationFailed,
)
from story_game.infrastructure.diagnostics import RouterDiagnosticsLog
from story_game.utils.logging import log_context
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


def test_no_diagnostic_event_schema_carries_a_free_text_field() -> None:
    """The safety guarantee is structural: nothing to log means nothing can leak."""
    allowed_free_text_fields = {"message", "detail", "reason"}
    for event_type in (
        ModelCallFailed,
        SummaryGenerationFailed,
        ProposalRejected,
        ProposalItemCleaned,
    ProposalItemDropped,
        ProposalPartiallyApproved,
        RevisionConflict,
        FrontendToolingError,
    ):
        for field in dataclasses.fields(event_type):
            assert field.name in allowed_free_text_fields or field.type in (
                "str",
                "str | None",
                "bool",
                "LLMError",
                "RefShape | None",
                # TASK-077: closed enums, counts and flags carry no free text.
                "InvariantCode | None",
                "RelationKind | None",
                "EntityKind | None",
                "int | None",
                "bool | None",
                # TASK-091: closed enum, counts and the (area, position) pair.
                "DropCause | None",
                "tuple[str, int] | None",
                "int",
                # Which kind of proposal was approved; a closed enum.
                "ProposalOrigin",
                # TASK-101: closed enum.
                "CleanCause",
            ), f"{event_type.__name__}.{field.name} sieht nach Rohdaten aus"


def test_proposal_events_name_the_proposal_they_belong_to() -> None:
    dropped = ProposalItemDropped(area="added_links", index=0)
    partial = ProposalPartiallyApproved(approved=1, dropped=1)

    assert dropped.log_fields()["proposal"] == "turn"
    assert partial.log_fields()["proposal"] == "turn"
    initial = ProposalOrigin.INITIAL_WORLD
    assert ProposalItemDropped(
        proposal=initial, area="added_links", index=0
    ).log_fields()["proposal"] == "initial_world"
    assert ProposalPartiallyApproved(
        proposal=initial, approved=1, dropped=1
    ).log_fields()["proposal"] == "initial_world"


def test_frontend_tooling_error_renders_as_warning_with_its_fields() -> None:
    log, sinks = _setup()

    log.record(
        FrontendToolingError(
            source="wizard.handleCreateProposal",
            message="Failed to fetch",
            url="https://story-game.example/wizard",
            user_agent="test-agent/1.0",
        )
    )

    assert len(sinks["operational"].entries) == 1
    entry = sinks["operational"].entries[0]
    assert entry["event"] == "frontend_tooling_error"
    assert entry["source"] == "wizard.handleCreateProposal"
    assert entry["message"] == "Failed to fetch"
    assert entry["url"] == "https://story-game.example/wizard"
    assert entry["user_agent"] == "test-agent/1.0"


def test_event_without_run_id_keeps_run_and_input_id_from_context() -> None:
    """Ein Event ohne eigene ``run_id`` übernimmt Kontextwerte statt ``null``."""
    log, sinks = _setup()
    with log_context.bind(run_id="run-ctx", input_id="input-ctx"):
        log.record(ProposalRejected(reason="x"))
        log.record(RevisionConflict(detail="stale", run_id="run-own"))

    entries = sinks["operational"].entries
    assert entries[0]["run_id"] == "run-ctx"
    assert entries[0]["input_id"] == "input-ctx"
    assert entries[1]["run_id"] == "run-own"
    assert entries[1]["input_id"] == "input-ctx"
