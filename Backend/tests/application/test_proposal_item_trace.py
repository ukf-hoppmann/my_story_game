"""TASK-076: every proposal item and the checks derived from it are traced."""

from __future__ import annotations

import pytest

from story_game.application.diagnostics import Ident, RefShape
from story_game.application.llm import (
    CandidateEntity,
    CandidateCondition,
    CandidateEntityUpdate,
    CandidateFact,
    CandidateLink,
    CandidateRemoval,
    CandidateSceneReference,
    TurnChangeCandidate,
)
from story_game.domain import ActorRole, EntityKind, RelationKind
from tests.application import test_approve_story_turn_changes as support
from tests.application import turn_context_world as w
from tests.application.diagnostics_double import FakeDiagnosticsLog


def cut_projection():
    """A register too small for the world, so that some entries are outside."""
    return support.projection(max_detailed=5, max_register=6)


def run(candidate: TurnChangeCandidate, shown=None) -> FakeDiagnosticsLog:
    diagnostics = FakeDiagnosticsLog()
    support.approve(candidate, diagnostics, shown=shown)
    return diagnostics


def items(diagnostics: FakeDiagnosticsLog) -> dict[tuple[str, int], dict[str, object]]:
    return {
        (fields["area"].value, fields["index"]): fields
        for step, fields in diagnostics.traced
        if step == "proposal_item"
    }


def outside_context_entity():
    inside = set(cut_projection().entity_handles.values())
    return next(e for e in w.entities() if e.id not in inside)


def test_a_link_item_describes_both_refs() -> None:
    maren = support.handle_of(w.MAREN)
    tavern = support.handle_of(w.TAVERN)
    diagnostics = run(
        TurnChangeCandidate(
            new_entities=(CandidateEntity("ne1", EntityKind.ITEM, "Krug", aliases=("Becher",)),),
            added_links=(
                CandidateLink(maren, "ne1", RelationKind.POSSESSES, quantity=2, description="Er trägt ihn."),
                CandidateLink("ne1", "lotta", RelationKind.LOCATED_IN),
            ),
        )
    )

    link = items(diagnostics)[("added_links", 0)]
    assert link["kind"] is RelationKind.POSSESSES
    assert link["quantity"] == 2
    assert link["description_chars"] == len("Er trägt ihn.")
    assert link["source_ref_shape"] is RefShape.HANDLE
    assert (link["source_resolved"], link["source_new"]) == (True, False)
    assert link["source_kind"] is EntityKind.CHARACTER
    assert link["source_actor"] is True
    assert link["target_ref_shape"] is RefShape.LOCAL
    assert (link["target_resolved"], link["target_new"]) == (True, True)
    assert link["target_kind"] is EntityKind.ITEM
    assert link["target_actor"] is False
    broken = items(diagnostics)[("added_links", 1)]
    assert broken["target_ref_shape"] is RefShape.NAME_LIKE
    assert broken["target_resolved"] is False
    assert broken["target_kind"] is None
    del tavern


def test_new_entities_updates_and_facts_are_described_without_text() -> None:
    maren = support.handle_of(w.MAREN)
    diagnostics = run(
        TurnChangeCandidate(
            new_entities=(
                CandidateEntity("ne1", EntityKind.CHARACTER, "Geheimname", aliases=("A", "B")),
            ),
            entity_updates=(CandidateEntityUpdate(
                maren, added_conditions=(CandidateCondition("Neu"),), aliases=("M",)
            ),),
            added_facts=(CandidateFact("Geheimaussage", subject_ref=maren),),
            removed_facts=(CandidateRemoval("f1"),),
            removed_links=(CandidateRemoval("l1"),),
            scene=(CandidateSceneReference(support.handle_of(w.TAVERN)),),
        )
    )

    seen = items(diagnostics)
    new = seen[("new_entities", 0)]
    assert new["kind"] is EntityKind.CHARACTER
    assert new["alias_count"] == 2
    assert new["role"] is None
    assert new["actor"] is False
    update = seen[("entity_updates", 0)]
    assert update["changed_fields"] == (Ident("added_conditions"), Ident("aliases"))
    assert update["handle_ref_shape"] is RefShape.HANDLE
    assert update["handle_kind"] is EntityKind.CHARACTER
    assert update["handle_actor"] is True
    fact = seen[("added_facts", 0)]
    assert fact["statement_chars"] == len("Geheimaussage")
    assert fact["subject_ref_shape"] is RefShape.HANDLE
    assert seen[("removed_facts", 0)]["handle_resolved"] is True
    assert seen[("removed_links", 0)]["handle_resolved"] is True
    assert seen[("scene", 0)]["scene_resolved"] is True
    assert "Geheim" not in repr(diagnostics.traced)


def test_a_summary_line_counts_the_items_per_area() -> None:
    diagnostics = run(
        TurnChangeCandidate(
            new_entities=(CandidateEntity("ne1", EntityKind.ITEM, "Krug"),),
            added_facts=(CandidateFact("a"), CandidateFact("b")),
        )
    )

    (summary,) = [f for s, f in diagnostics.traced if s == "proposal_summary"]
    assert summary["new_entities"] == 1
    assert summary["added_facts"] == 2
    assert summary["entity_updates"] == 0
    assert summary["total"] == 3


def test_an_unknown_ref_matching_a_known_name_names_its_handle() -> None:
    diagnostics = run(
        TurnChangeCandidate(
            added_facts=(
                CandidateFact("x", subject_ref=" maren "),
                CandidateFact("y", subject_ref="DER WIRT"),
            )
        )
    )

    seen = items(diagnostics)
    by_name = seen[("added_facts", 0)]
    assert by_name["subject_ref_shape"] is RefShape.NAME_LIKE
    assert by_name["subject_name_match"] == Ident(support.handle_of(w.MAREN))
    assert by_name["subject_matched_outside_context"] is False
    assert by_name["subject_match_count"] == 1
    by_alias = seen[("added_facts", 1)]
    assert by_alias["subject_name_match"] == Ident(support.handle_of(w.WIRT))


def test_a_name_match_outside_the_context_is_flagged_without_a_handle() -> None:
    outside = outside_context_entity()
    diagnostics = run(
        TurnChangeCandidate(added_facts=(CandidateFact("x", subject_ref=outside.label.upper()),)),
        cut_projection(),
    )

    fact = items(diagnostics)[("added_facts", 0)]
    assert fact["subject_name_match"] is None
    assert fact["subject_matched_outside_context"] is True
    assert fact["subject_match_count"] == 1
    assert outside.label not in repr(diagnostics.traced)


def test_an_unknown_ref_without_any_match_has_no_hit() -> None:
    diagnostics = run(
        TurnChangeCandidate(added_facts=(CandidateFact("x", subject_ref="Niemand"),))
    )

    fact = items(diagnostics)[("added_facts", 0)]
    assert fact["subject_match_count"] == 0
    assert fact["subject_name_match"] is None
    assert fact["subject_matched_outside_context"] is False


def test_a_new_entity_with_an_existing_name_names_the_existing_handle() -> None:
    outside = outside_context_entity()
    diagnostics = run(
        TurnChangeCandidate(
            new_entities=(
                CandidateEntity("ne1", EntityKind.CHARACTER, "maren"),
                CandidateEntity("ne2", EntityKind.LOCATION, outside.label),
                CandidateEntity("ne3", EntityKind.ITEM, "Völlig neu"),
            )
        ),
        cut_projection(),
    )

    seen = items(diagnostics)
    assert seen[("new_entities", 0)]["same_name_as"] == Ident(support.handle_of(w.MAREN))
    assert seen[("new_entities", 0)]["same_name_outside_context"] is False
    assert seen[("new_entities", 1)]["same_name_as"] is None
    assert seen[("new_entities", 1)]["same_name_outside_context"] is True
    assert seen[("new_entities", 2)]["same_name_count"] == 0


@pytest.mark.parametrize(
    ("kind", "same_as", "state", "handle"),
    [
        (EntityKind.CHARACTER, None, "none", None),
        (EntityKind.CHARACTER, support.handle_of(w.MAREN), "valid", support.handle_of(w.MAREN)),
        (EntityKind.CREATURE, support.handle_of(w.MAREN), "valid", support.handle_of(w.MAREN)),
        (EntityKind.CHARACTER, "e999", "unknown", None),
        (EntityKind.CHARACTER, "l1", "unknown", None),
        (EntityKind.CHARACTER, "Geheimname", "unknown", None),
        (EntityKind.CHARACTER, support.handle_of(w.TAVERN), "wrong_kind", None),
    ],
)
def test_a_new_entity_traces_what_its_same_as_is_worth(kind, same_as, state, handle) -> None:
    diagnostics = run(
        TurnChangeCandidate(
            new_entities=(CandidateEntity("ne1", kind, "Völlig neu", same_as=same_as),)
        )
    )

    fields = items(diagnostics)[("new_entities", 0)]
    assert fields["same_as_state"] == Ident(state)
    assert fields["same_as"] == (None if handle is None else Ident(handle))
    assert "Geheimname" not in repr(fields) and "Völlig neu" not in repr(fields)
