"""Handles of the call never end up in stored text (TASK-102, rule 2)."""

from __future__ import annotations

from itertools import count

import pytest

from story_game.application.approve_initial_world import (
    ApproveInitialWorld,
    ApproveInitialWorldRequest,
)
from story_game.application.approve_world_changes import (
    ApprovedWorldChanges,
    ApproveWorldChanges,
    ApproveWorldChangesRequest,
)
from story_game.application.diagnostics import (
    ProposalItemTrimmed,
    ProposalOrigin,
)
from story_game.application.llm import (
    CandidateCondition,
    CandidateEntity,
    CandidateEntityUpdate,
    CandidateFact,
    CandidateLink,
    TurnChangeCandidate,
    WorldInitializationCandidate,
)
from story_game.domain import (
    ActorProfile,
    ActorRole,
    AddFact,
    AddLink,
    CreateEntity,
    EntityKind,
    InvariantCode,
    RelationKind,
    StorySequence,
    UpdateEntity,
    WorldEntity,
    WorldState,
)
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.ids import sid

MAREN = sid("maren")
MILL = sid("mill")
HANDLES = {"e1": MAREN, "e2": MILL}
LINK_HANDLES = {"l1": sid("link")}
FACT_HANDLES = {"f1": sid("fact")}


def world() -> WorldState:
    return WorldState(
        entities=(
            WorldEntity(
                MAREN, EntityKind.CHARACTER, "Maren", actor=ActorProfile(ActorRole.NEUTRAL)
            ),
            WorldEntity(MILL, EntityKind.LOCATION, "Mühle"),
        )
    )


def approve(
    candidate: TurnChangeCandidate, diagnostics: FakeDiagnosticsLog | None = None
) -> ApprovedWorldChanges:
    numbers = count(1)
    current = world()
    changes = (
        ApproveWorldChanges(
            lambda: sid(f"new-{next(numbers)}"), diagnostics or FakeDiagnosticsLog()
        )
        .apply(
            ApproveWorldChangesRequest(
                world=current,
                candidate=candidate,
                origin=ProposalOrigin.TURN,
                entity_handles=HANDLES,
                link_handles=LINK_HANDLES,
                fact_handles=FACT_HANDLES,
                sequence=StorySequence(2),
            )
        )
        .data
    )
    for item in changes.operations:
        current = current.apply_operation(item.operation)
    return changes


def operations_of(changes: ApprovedWorldChanges, kind: type) -> list:
    return [item.operation for item in changes.operations if isinstance(item.operation, kind)]


def statement(text: str, *entities: CandidateEntity) -> str:
    changes = approve(
        TurnChangeCandidate(new_entities=entities, added_facts=(CandidateFact(text),))
    )
    return operations_of(changes, AddFact)[0].fact.statement


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("e1 kennt die e2.", "Maren kennt die Mühle."),
        ("Die Frau (e1) lacht.", "Die Frau lacht."),
        ("Die Frau [e1, e2] lacht.", "Die Frau lacht."),
        ("Die Hand von e1 (rot) zittert.", "Die Hand von Maren (rot) zittert."),
        ("Er wohnt hier l1 .", "Er wohnt hier."),
        ("f1: Er lacht.", "Er lacht."),
        ("Er lacht, l1, laut.", "Er lacht, laut."),
        ("Die E1 ist eine Straße, e11 auch, e1x nicht.", "Die E1 ist eine Straße, e11 auch, e1x nicht."),
        ("e7 und l9 gibt es nicht.", "e7 und l9 gibt es nicht."),
    ],
)
def test_handles_of_the_call_are_replaced_by_names_or_removed(text, expected) -> None:
    assert statement(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Sie folgt wächter_1.", "Sie folgt Jon."),
        ("Sie folgt Wächter_1.", "Sie folgt Jon."),
        ("Sie folgt npc2 (wächter_1).", "Sie folgt Bea."),
        ("Der bote ruft.", "Der bote ruft."),
    ],
)
def test_a_local_reference_is_replaced_only_with_a_digit_or_underscore(text, expected) -> None:
    entities = (
        CandidateEntity("wächter_1", EntityKind.CHARACTER, "Jon"),
        CandidateEntity("npc2", EntityKind.CHARACTER, "Bea"),
        CandidateEntity("bote", EntityKind.CHARACTER, "Kurt"),
    )

    assert statement(text, *entities) == expected


def test_every_text_field_is_cleaned_but_references_and_evidence_are_not() -> None:
    changes = approve(
        TurnChangeCandidate(
            new_entities=(
                CandidateEntity(
                    "n_1",
                    EntityKind.ITEM,
                    "Schlüssel zu e2",
                    "Liegt bei e1.",
                    conditions=(CandidateCondition("nass von e2", "seit e1 da war"),),
                    aliases=("Bund (l1)",),
                    evidence="e1 nimmt ihn",
                ),
            ),
            entity_updates=(
                CandidateEntityUpdate(
                    "e1",
                    added_conditions=(CandidateCondition("allein in e2", "ohne n_1"),),
                    aliases=("Müllerin (e1)",),
                ),
            ),
            added_links=(
                CandidateLink("e1", "n_1", RelationKind.POSSESSES, description="seit e2"),
            ),
        )
    )

    entity = operations_of(changes, CreateEntity)[0].entity
    assert (entity.label, entity.description) == ("Schlüssel zu Mühle", "Liegt bei Maren.")
    assert entity.aliases == ("Bund",)
    assert [(c.name, c.description) for c in entity.conditions] == [
        ("nass von Mühle", "seit Maren da war")
    ]
    updated = operations_of(changes, UpdateEntity)[0].entity
    assert updated.aliases == ("Müllerin",)
    assert [(c.name, c.description) for c in updated.conditions] == [
        ("allein in Mühle", "ohne Schlüssel zu Mühle")
    ]
    assert operations_of(changes, AddLink)[0].link.description == "seit Mühle"
    assert changes.operations[0].evidence in (None, "e1 nimmt ihn")
    assert "e1 nimmt ihn" in [item.evidence for item in changes.operations]


def test_aliases_that_are_only_a_handle_or_become_duplicates_are_removed() -> None:
    changes = approve(
        TurnChangeCandidate(
            new_entities=(
                CandidateEntity(
                    "n_1",
                    EntityKind.ITEM,
                    "Ring",
                    aliases=("e1", "(l1)", "Reif", "Reif (e2)", "Ring (e1)"),
                ),
            )
        )
    )

    assert operations_of(changes, CreateEntity)[0].entity.aliases == ("Reif",)


def test_a_required_text_that_would_be_empty_stays_as_it_was() -> None:
    changes = approve(
        TurnChangeCandidate(
            new_entities=(CandidateEntity("n_1", EntityKind.ITEM, "l1", "(f1)"),),
            added_facts=(CandidateFact("f1."),),
        )
    )

    entity = operations_of(changes, CreateEntity)[0].entity
    assert (entity.label, entity.description) == ("l1", "")
    assert operations_of(changes, AddFact)[0].fact.statement == "f1."


def test_replaced_handles_are_reported_with_their_number_and_without_text() -> None:
    diagnostics = FakeDiagnosticsLog()

    changes = approve(
        TurnChangeCandidate(added_facts=(CandidateFact("e1 ist in e2 (l1)."),)),
        diagnostics,
    )

    assert changes.dropped == ()
    events = [e for e in diagnostics.recorded if isinstance(e, ProposalItemTrimmed)]
    assert [(e.area, e.index, e.code, e.count) for e in events] == [
        ("added_facts", 0, InvariantCode.HANDLE_IN_TEXT, 3)
    ]
    assert "Maren" not in str(events[0].log_fields())


def test_the_game_start_replaces_local_references_too() -> None:
    result = ApproveInitialWorld().apply(
        ApproveInitialWorldRequest(
            WorldInitializationCandidate(
                entities=(
                    CandidateEntity("Char_1", EntityKind.CHARACTER, "Maren"),
                    CandidateEntity(
                        "Loc_1", EntityKind.LOCATION, "Mühle", "Hier lebt Char_1 (loc_1)."
                    ),
                )
            )
        )
    )

    assert [e.description for e in result.data.entities] == ["", "Hier lebt Maren."]
