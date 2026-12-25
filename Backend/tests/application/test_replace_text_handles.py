"""Handles of the call do not stay in texts to be stored (TASK-102, rule 1)."""

from __future__ import annotations

import pytest

from story_game.application.diagnostics import CleanCause
from story_game.application.llm import (
    CandidateCondition,
    CandidateEntity,
    CandidateEntityUpdate,
    CandidateFact,
    CandidateLink,
    CandidateRemoval,
    TurnChangeCandidate,
)
from story_game.application.replace_text_handles import (
    ReplaceTextHandles,
    ReplaceTextHandlesRequest,
)
from story_game.domain import EntityKind, RelationKind
from tests.application.fixed_rules_world import BRIN, HANDLES, Approval, world


def replaced(statement: str) -> str:
    entities = {handle: world().entity(entity_id) for handle, entity_id in HANDLES.items()}
    result = ReplaceTextHandles().apply(
        ReplaceTextHandlesRequest(
            TurnChangeCandidate(added_facts=(CandidateFact(statement),)), entities
        )
    ).data
    return result.candidate.added_facts[0].statement


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ("e1 schuldet e2 Geld.", "Brin schuldet Hans Geld."),
        ("e1: schläft schlecht.", "schläft schlecht."),
        ("Brin (e1) wartet.", "Brin wartet."),
        ("die Wirtin [e1] wartet.", "die Wirtin wartet."),
        ("Brin e1 wartet.", "Brin wartet."),
        ("Der Gast (e1) wartet.", "Der Gast (Brin) wartet."),
        ("e1's Schlüssel fehlt.", "Brins Schlüssel fehlt."),
        ("e2’s Schlüssel fehlt.", "Hans' Schlüssel fehlt."),
        ("Ende, e1.", "Ende, Brin."),
        ("e1:", "Brin:"),
    ],
)
def test_a_known_handle_gives_way_to_the_name(before, after) -> None:
    assert replaced(before) == after


@pytest.mark.parametrize(
    "text", ["e99 wartet.", "Zimmer e10 ist leer.", "Die Re1he.", "Formel e1-b gilt."]
)
def test_an_unknown_or_embedded_handle_stays(text) -> None:
    assert replaced(text) == text


def test_every_text_to_store_is_cleaned_and_reference_fields_stay() -> None:
    approval = Approval(
        TurnChangeCandidate(
            new_entities=(
                CandidateEntity(
                    "n1",
                    EntityKind.ITEM,
                    "e1's Truhe",
                    description="Gehört e1.",
                    conditions=(CandidateCondition("von e1 verschlossen"),),
                    aliases=("Truhe von e2", "Truhe von Hans"),
                ),
            ),
            entity_updates=(
                CandidateEntityUpdate(
                    "e1",
                    new_conditions=(CandidateCondition("böse auf e2"),),
                    aliases=("e1", "die Schankfrau"),
                ),
            ),
            added_links=(
                CandidateLink("e1", "n1", RelationKind.RELATED_TO, description="e1 hütet sie"),
            ),
            added_facts=(CandidateFact("e1: traut e2 nicht.", subject_ref="e1"),),
        )
    )

    state = approval.state()
    chest = next(e for e in state.entities if e.label == "Brins Truhe")
    assert chest.description == "Gehört Brin."
    assert [c.name for c in chest.conditions] == ["von Brin verschlossen"]
    assert chest.aliases == ("Truhe von Hans",)
    brin = state.entity(BRIN)
    assert [c.name for c in brin.conditions] == ["böse auf Hans"]
    assert brin.aliases == ("die Wirtin", "die Schankfrau")
    assert any(link.description == "Brin hütet sie" for link in state.links)
    assert any(fact.statement == "traut Hans nicht." for fact in state.facts)
    assert approval.dropped == []
    assert approval.cleaned == [
        ("new_entities", 0, CleanCause.HANDLE_IN_TEXT, 4),
        ("entity_updates", 0, CleanCause.HANDLE_IN_TEXT, 2),
        ("added_links", 0, CleanCause.HANDLE_IN_TEXT, 1),
        ("added_facts", 0, CleanCause.HANDLE_IN_TEXT, 2),
    ]
    approval.assert_no_text_logged("Brin", "Hans", "Truhe")


def test_an_ended_condition_is_compared_without_the_handle() -> None:
    approval = Approval(
        TurnChangeCandidate(
            entity_updates=(
                CandidateEntityUpdate("e1", ended_conditions=("böse auf e2",)),
            )
        )
    )

    assert approval.cleaned == [
        ("entity_updates", 0, CleanCause.HANDLE_IN_TEXT, 1),
        ("entity_updates", 0, CleanCause.UNKNOWN_CONDITION, 1),
    ]
    content = [t for k, _, t in approval.diagnostics.contents if t.get("cause") == "unknown_condition"]
    assert content[0]["removed"] == ["böse auf Hans"]


def test_a_removal_keeps_its_handle() -> None:
    approval = Approval(TurnChangeCandidate(removed_facts=(CandidateRemoval("f2"),)))

    assert approval.dropped == [] and approval.cleaned == []
