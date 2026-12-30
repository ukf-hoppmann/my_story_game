"""The fixed approval rules at game start and together (TASK-102)."""

from __future__ import annotations

from story_game.application.world_approval.approve_initial_world import (
    ApproveInitialWorldRequest,
    build_approve_initial_world,
)
from story_game.application.diagnostics import DropCause, ProposalItemDropped
from story_game.application.llm import (
    CandidateCondition,
    CandidateEntity,
    CandidateEntityUpdate,
    CandidateFact,
    CandidateLink,
    CandidateRemoval,
    TurnChangeCandidate,
)
from story_game.domain import EntityKind, RelationKind
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.application.fixed_rules_world import FLASK, Approval
from tests.ids import sid
from tests.helpers.opening_candidate import opening_candidate


def test_the_game_start_drops_body_parts_and_equal_entries_only() -> None:
    numbers = iter(range(100))
    diagnostics = FakeDiagnosticsLog()

    world = build_approve_initial_world(
        lambda: sid(f"start-{next(numbers)}"), diagnostics
    ).apply(
        ApproveInitialWorldRequest(
            opening_candidate(
                entities=(
                    CandidateEntity("n1", EntityKind.CHARACTER, "Sela"),
                    CandidateEntity("n2", EntityKind.ITEM, "Selas Stimme"),
                    CandidateEntity("n3", EntityKind.ITEM, "Selas Korb"),
                ),
                facts=(
                    CandidateFact("Sela wohnt am Fluss.", subject_ref="n1"),
                    CandidateFact("sela wohnt am fluss", subject_ref="n1"),
                    CandidateFact("e1: gilt hier nicht als Kürzel."),
                ),
            )
        )
    ).data

    assert [e.label for e in world.entities] == ["Sela", "Selas Korb"]
    assert [f.statement for f in world.facts] == [
        "Sela wohnt am Fluss.",
        "e1: gilt hier nicht als Kürzel.",
    ]
    assert [
        (e.area, e.index, e.cause)
        for e in diagnostics.recorded
        if isinstance(e, ProposalItemDropped)
    ] == [
        ("new_entities", 1, DropCause.BODY_PART),
        ("added_facts", 1, DropCause.DUPLICATE),
    ]


def test_an_update_keeps_an_item_that_a_namesake_would_replace() -> None:
    approval = Approval(
        TurnChangeCandidate(
            new_entities=(CandidateEntity("n1", EntityKind.ITEM, "Trinkflasche"),),
            entity_updates=(
                CandidateEntityUpdate("e6", new_conditions=(CandidateCondition("leer"),)),
            ),
            added_links=(CandidateLink("e1", "n1", RelationKind.POSSESSES),),
            deactivated_entities=(CandidateRemoval("e6"),),
        )
    )

    state = approval.state()
    assert [e.id for e in state.entities if e.label == "Trinkflasche"] == [FLASK]
    assert state.entity(FLASK).inactive_at is None
    assert [c.name for c in state.entity(FLASK).conditions] == ["leer"]
