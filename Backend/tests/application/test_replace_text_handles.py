"""Handles of the call do not stay in texts to be stored (TASK-102, rule 1)."""

from __future__ import annotations

from dataclasses import replace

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
from story_game.application.world_approval.replace_text_handles import (
    ReplaceTextHandles,
    ReplaceTextHandlesRequest,
)
from story_game.domain import EntityKind, RelationKind
from tests.application.fixed_rules_world import BRIN, HANDLES, Approval, world


def replaced(statement: str, *new: CandidateEntity) -> str:
    entities = {handle: world().entity(entity_id) for handle, entity_id in HANDLES.items()}
    result = ReplaceTextHandles().apply(
        ReplaceTextHandlesRequest(
            TurnChangeCandidate(
                new_entities=new, added_facts=(CandidateFact(statement),)
            ),
            entities,
            nameless=frozenset({"l1", "l2", "f1", "f2"}),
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
        ("e1 (Brin) wartet.", "Brin wartet."),
        ("e1 (die Wirtin) wartet.", "die Wirtin wartet."),
        ("e1 (müde) wartet.", "Brin (müde) wartet."),
        ("Das Tuch in e1 (Brin)s Hand.", "Das Tuch in Brins Hand."),
        ("Brin e1's Schlüssel fehlt.", "Brins Schlüssel fehlt."),
        ("Beide (e1, e2) warten.", "Beide (Brin, Hans) warten."),
    ],
)
def test_a_known_handle_gives_way_to_the_name(before, after) -> None:
    assert replaced(before) == after


@pytest.mark.parametrize(
    "text", ["e99 wartet.", "Zimmer e10 ist leer.", "Die Re1he.", "Formel e1-b gilt."]
)
def test_an_unknown_or_embedded_handle_stays(text) -> None:
    assert replaced(text) == text


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ("Brin (e1, l1) wartet.", "Brin wartet."),
        ("Es regnet (f1).", "Es regnet."),
        ("f2: Es regnet.", "Es regnet."),
        ("Es regnet f1, immer noch.", "Es regnet, immer noch."),
        ("f1", "f1"),
        ("Die F1 startet, l9 auch.", "Die F1 startet, l9 auch."),
    ],
)
def test_a_handle_without_a_name_goes(before, after) -> None:
    assert replaced(before) == after


LAMP = CandidateEntity("n1", EntityKind.ITEM, "Lampe")


@pytest.mark.parametrize(
    ("before", "after", "new"),
    [
        ("n1 leuchtet.", "Lampe leuchtet.", LAMP),
        ("Die Lampe (n1) leuchtet.", "Die Lampe leuchtet.", LAMP),
        ("N1: leuchtet.", "leuchtet.", LAMP),
        ("alte_lampe leuchtet.", "Lampe leuchtet.", replace(LAMP, local_ref="alte_lampe")),
        ("l1 leuchtet.", "Lampe leuchtet.", replace(LAMP, local_ref="l1")),
        ("e1 wartet.", "Brin wartet.", replace(LAMP, local_ref="e1")),
        ("Die lampe leuchtet.", "Die lampe leuchtet.", replace(LAMP, local_ref="lampe", label="Öllicht")),
        ("n1 leuchtet.", "Brins Lampe leuchtet.", replace(LAMP, label="e1's Lampe")),
        ("n1 leuchtet.", "n1 leuchtet.", replace(LAMP, label="n1")),
    ],
)
def test_the_reference_of_a_new_entity_gives_way_to_its_name(before, after, new) -> None:
    assert replaced(before, new) == after


def test_a_reference_used_twice_stays() -> None:
    assert replaced("n1 leuchtet.", LAMP, replace(LAMP, label="Kerze")) == "n1 leuchtet."


def test_an_alias_or_description_that_is_only_a_handle_goes() -> None:
    result = ReplaceTextHandles().apply(
        ReplaceTextHandlesRequest(
            TurnChangeCandidate(
                new_entities=(
                    replace(LAMP, description="f1", aliases=("n1", "f1", "Funzel")),
                )
            ),
            {},
            nameless=frozenset({"f1"}),
        )
    ).data

    (lamp,) = result.candidate.new_entities
    assert (lamp.description, lamp.aliases) == ("", ("Funzel",))
    assert result.cleaned[0].removed == ("f1", "n1", "f1")


def test_the_approval_passes_the_handles_of_links_and_facts() -> None:
    approval = Approval(
        TurnChangeCandidate(added_facts=(CandidateFact("Es regnet (l1, f2)."),))
    )

    assert "Es regnet." in [f.statement for f in approval.state().facts]
    assert approval.cleaned == [("added_facts", 0, CleanCause.HANDLE_IN_TEXT, 2)]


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
                    new_name="e1: Brinhild",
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
    assert (brin.label, brin.aliases) == ("Brinhild", ("Brin", "die Wirtin", "die Schankfrau"))
    assert any(link.description == "Brin hütet sie" for link in state.links)
    assert any(fact.statement == "traut Hans nicht." for fact in state.facts)
    assert approval.dropped == []
    assert approval.cleaned == [
        ("new_entities", 0, CleanCause.HANDLE_IN_TEXT, 4),
        ("entity_updates", 0, CleanCause.HANDLE_IN_TEXT, 3),
        ("added_links", 0, CleanCause.HANDLE_IN_TEXT, 1),
        ("added_facts", 0, CleanCause.HANDLE_IN_TEXT, 2),
        ("new_entities", 0, CleanCause.PLACED_IN_SCENE, 1),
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
