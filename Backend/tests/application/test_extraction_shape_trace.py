"""TASK-076: structure of the extraction projection and checks against the narration."""

from __future__ import annotations

from story_game.application import Success
from story_game.application.diagnostics import Ident
from story_game.application.extract_story_turn_changes import (
    ExtractStoryTurnChangesRequest,
    build_extract_story_turn_changes,
)
from story_game.application.llm import (
    CandidateEntity,
    CandidateFact,
    ExtractionPromptSelectionResolver,
    TurnChangeCandidate,
)
from story_game.application.llm.turn_extraction import CandidateRemoval
from story_game.domain import ActorRole, EntityKind, RelationKind
from story_game.infrastructure.llm import FilePromptPackageCatalog
from tests.application import test_extract_story_turn_changes as support
from tests.application import turn_context_world as w
from tests.application.diagnostics_double import FakeDiagnosticsLog

NARRATION = "Maren grüßt DER  Wirt am Feuer.\nDie Lampe brennt."


def run(candidate: TurnChangeCandidate, narration: str = NARRATION):
    diagnostics = FakeDiagnosticsLog()
    result = build_extract_story_turn_changes(
        ExtractionPromptSelectionResolver(FilePromptPackageCatalog(support.PROMPT_ROOT)),
        support.FixedConfigurationResolver(),
        support.RecordingExtractor(Success(candidate)),
        diagnostics,
    ).apply(ExtractStoryTurnChangesRequest(w.world(), (w.MAREN,), w.configuration(), narration))
    assert isinstance(result, Success)
    return result.data.projection, diagnostics


def step(diagnostics: FakeDiagnosticsLog, name: str) -> list[dict[str, object]]:
    return [fields for traced, fields in diagnostics.traced if traced == name]


def handle_of(projection, label: str) -> str:
    return next(h for h, shape in projection.entity_shapes.items() if shape.names[0] == label)


def test_projection_structure_is_traced_as_handles_types_and_triples() -> None:
    projection, diagnostics = run(TurnChangeCandidate())

    (traced,) = step(diagnostics, "turn_projection")
    maren = handle_of(projection, "Maren")
    tavern = handle_of(projection, "Wirtshaus")
    assert (Ident(maren), EntityKind.CHARACTER, ActorRole.PLAYER, True) in traced["entities"]
    assert (Ident(tavern), EntityKind.LOCATION, None, False) in traced["entities"]
    located = next(
        h for h, s in projection.link_shapes.items()
        if s.kind is RelationKind.LOCATED_IN and s.source == maren
    )
    assert (Ident(located), Ident(maren), RelationKind.LOCATED_IN, Ident(tavern)) in traced["links"]
    assert traced["entity_count"] == len(projection.entity_handles)
    assert traced["detailed_count"] == len(projection.detailed_handles)
    assert traced["detailed_count"] < traced["entity_count"]
    assert traced["link_count"] == len(projection.link_handles)
    assert traced["fact_count"] == len(projection.fact_handles)
    assert traced["truncated"] is False


def test_narration_mentions_use_label_or_alias_and_the_length() -> None:
    projection, diagnostics = run(TurnChangeCandidate())

    (traced,) = step(diagnostics, "narration_mentions")
    assert traced["narration_chars"] == len(NARRATION)
    assert set(traced["handles"]) == {
        Ident(handle_of(projection, "Maren")),
        Ident(handle_of(projection, "Bertram")),  # via alias "der Wirt"
    }


def test_evidence_is_checked_against_the_narration_ignoring_case_and_spacing() -> None:
    candidate = TurnChangeCandidate(
        new_entities=(
            CandidateEntity("ne1", EntityKind.ITEM, "Krug", evidence="der wirt am feuer"),
        ),
        added_facts=(
            CandidateFact("Es ist kalt.", evidence="Es schneit"),
            CandidateFact("Ohne Beleg."),
        ),
        removed_links=(CandidateRemoval("l1", evidence="Die  Lampe brennt."),),
    )

    _, diagnostics = run(candidate)

    checks = {
        (f["area"], f["index"]): f for f in step(diagnostics, "evidence_check")
    }
    assert checks[(Ident("new_entities"), 0)]["in_narration"] is True
    assert checks[(Ident("added_facts"), 0)]["in_narration"] is False
    assert checks[(Ident("added_facts"), 1)]["has_evidence"] is False
    assert checks[(Ident("added_facts"), 1)]["in_narration"] is None
    assert checks[(Ident("removed_links"), 0)]["in_narration"] is True


def test_no_text_of_the_narration_or_candidate_reaches_the_analysis_lines() -> None:
    candidate = TurnChangeCandidate(
        added_facts=(CandidateFact("Geheimaussage", evidence="Geheimbeleg"),),
    )

    _, diagnostics = run(candidate)

    for name in ("turn_projection", "narration_mentions", "evidence_check"):
        assert "Geheim" not in repr(step(diagnostics, name))
        assert "Maren" not in repr(step(diagnostics, name))


def test_the_request_line_carries_the_base_revision_as_a_plain_number() -> None:
    diagnostics = FakeDiagnosticsLog()
    build_extract_story_turn_changes(
        ExtractionPromptSelectionResolver(FilePromptPackageCatalog(support.PROMPT_ROOT)),
        support.FixedConfigurationResolver(),
        support.RecordingExtractor(Success(TurnChangeCandidate())),
        diagnostics,
    ).apply(
        ExtractStoryTurnChangesRequest(
            w.world(), (w.MAREN,), w.configuration(), NARRATION, base_revision=7
        )
    )

    (traced,) = step(diagnostics, "extract_story_turn_changes.request")
    assert traced["base_revision"] == 7
    assert type(traced["base_revision"]) is int


def test_the_request_line_leaves_the_base_revision_out_when_unknown() -> None:
    _, diagnostics = run(TurnChangeCandidate())

    (traced,) = step(diagnostics, "extract_story_turn_changes.request")
    assert "base_revision" not in traced
