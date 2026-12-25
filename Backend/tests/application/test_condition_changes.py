"""Conditions keep only what lasts and change as a delta (TASK-101)."""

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
    DropCause,
    ProposalApproved,
    ProposalItemDropped,
    ProposalItemTrimmed,
    ProposalOrigin,
)
from story_game.application.llm import (
    CandidateCondition,
    CandidateConditionLifetime,
    CandidateEntity,
    CandidateEntityUpdate,
    TurnChangeCandidate,
    WorldInitializationCandidate,
)
from story_game.domain import (
    Condition,
    EntityKind,
    InvariantCode,
    StorySequence,
    WorldEntity,
    WorldState,
)
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.ids import sid

BRIN = sid("brin")
MILL = sid("mill")
HANDLES = {"e1": BRIN, "e2": MILL}


def lasting(name: str, description: str = "") -> CandidateCondition:
    return CandidateCondition(name, description)


def momentary(name: str) -> CandidateCondition:
    return CandidateCondition(name, lifetime=CandidateConditionLifetime.MOMENTARY)


def world(*conditions: Condition) -> WorldState:
    return WorldState(
        entities=(
            WorldEntity(
                BRIN,
                EntityKind.CHARACTER,
                "Brin",
                "Der Müller.",
                conditions=conditions or (Condition("verletzt", "am Arm"), Condition("blind")),
                aliases=("der Müller",),
            ),
            WorldEntity(MILL, EntityKind.LOCATION, "Mühle"),
        )
    )


def approve(
    candidate: TurnChangeCandidate,
    current: WorldState | None = None,
    diagnostics: FakeDiagnosticsLog | None = None,
) -> tuple[ApprovedWorldChanges, WorldState]:
    numbers = count(1)
    current = current or world()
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
                sequence=StorySequence(2),
            )
        )
        .data
    )
    for item in changes.operations:
        current = current.apply_operation(item.operation)
    return changes, current


def updates(*items: CandidateEntityUpdate) -> TurnChangeCandidate:
    return TurnChangeCandidate(entity_updates=items)


def conditions_of(state: WorldState, entity_id=BRIN) -> list[tuple[str, str]]:
    return [(c.name, c.description) for c in state.entity(entity_id).conditions]


def events(diagnostics: FakeDiagnosticsLog, kind: type) -> list:
    return [event for event in diagnostics.recorded if isinstance(event, kind)]


def trimmed(diagnostics: FakeDiagnosticsLog) -> list[tuple]:
    return [
        (e.area, e.index, e.code, e.count)
        for e in events(diagnostics, ProposalItemTrimmed)
    ]


def test_an_update_adds_and_ends_conditions_and_keeps_the_rest() -> None:
    _, state = approve(
        updates(
            CandidateEntityUpdate(
                "e1",
                added_conditions=(lasting("müde"),),
                ended_conditions=(" VERLETZT ",),
            )
        )
    )

    assert conditions_of(state) == [("blind", ""), ("müde", "")]
    assert state.entity(BRIN).description == "Der Müller."


def test_a_known_name_is_not_added_twice_and_takes_the_new_description() -> None:
    _, state = approve(
        updates(
            CandidateEntityUpdate("e1", added_conditions=(lasting("Verletzt", "am Bein"),)),
        )
    )

    assert conditions_of(state) == [("verletzt", "am Bein"), ("blind", "")]


@pytest.mark.parametrize(
    "items",
    [
        (CandidateEntityUpdate("e1", added_conditions=(lasting("Verletzt"),)),),
        (
            CandidateEntityUpdate("e1", added_conditions=(lasting("verletzt", "am Bein"),)),
            CandidateEntityUpdate("e1", added_conditions=(lasting("verletzt"),)),
        ),
    ],
)
def test_a_known_condition_named_without_description_keeps_one(items) -> None:
    _, state = approve(updates(*items))

    expected = "am Bein" if len(items) > 1 else "am Arm"
    assert ("verletzt", expected) in conditions_of(state)


def test_a_condition_ended_and_added_in_one_proposal_counts_as_new() -> None:
    diagnostics = FakeDiagnosticsLog()

    _, state = approve(
        updates(
            CandidateEntityUpdate("e1", ended_conditions=("verletzt", "taub")),
            CandidateEntityUpdate(
                "e1", added_conditions=(lasting("verletzt", "neu"), lasting("taub"))
            ),
        ),
        diagnostics=diagnostics,
    )

    assert conditions_of(state) == [("verletzt", "neu"), ("blind", ""), ("taub", "")]
    assert trimmed(diagnostics) == []


def test_several_updates_of_one_entity_are_merged() -> None:
    _, state = approve(
        updates(
            CandidateEntityUpdate("e1", added_conditions=(lasting("müde"),)),
            CandidateEntityUpdate("e1", ended_conditions=("blind",)),
            CandidateEntityUpdate(
                "e1", added_conditions=(lasting("taub"), lasting("MÜDE", "sehr"))
            ),
        )
    )

    assert conditions_of(state) == [("verletzt", "am Arm"), ("MÜDE", "sehr"), ("taub", "")]


def test_momentary_conditions_are_trimmed_from_an_update_that_says_more() -> None:
    diagnostics = FakeDiagnosticsLog()

    changes, state = approve(
        updates(
            CandidateEntityUpdate(
                "e1",
                added_conditions=(momentary("lächelt"), momentary("kniet"), lasting("müde")),
            )
        ),
        diagnostics=diagnostics,
    )

    assert conditions_of(state)[-1] == ("müde", "")
    assert len(conditions_of(state)) == 3
    assert changes.dropped == ()
    assert trimmed(diagnostics) == [("entity_updates", 0, InvariantCode.MOMENTARY_CONDITION, 2)]
    (event,) = events(diagnostics, ProposalItemTrimmed)
    assert "lächelt" not in str(event.log_fields())
    assert any(
        ref.content_id == event.content_id and "lächelt" in str(texts)
        for _, ref, texts in diagnostics.contents
    )
    (approval,) = events(diagnostics, ProposalApproved)
    assert (approval.approved, approval.dropped) == (1, 0)


@pytest.mark.parametrize(
    "item",
    [
        CandidateEntityUpdate("e1", added_conditions=(momentary("lächelt"),)),
        CandidateEntityUpdate(
            "e1", added_conditions=(momentary("lächelt"),), ended_conditions=("taub",)
        ),
        CandidateEntityUpdate(
            "e1", added_conditions=(momentary("lächelt"),), aliases=("BRIN", "der müller")
        ),
    ],
    ids=["alone", "with an unknown end", "with known names only"],
)
def test_an_update_emptied_by_momentary_conditions_is_dropped(item) -> None:
    diagnostics = FakeDiagnosticsLog()

    changes, state = approve(updates(item), diagnostics=diagnostics)

    assert changes.operations == ()
    assert state == world()
    assert [(d.area, d.index, d.cause, d.code) for d in changes.dropped] == [
        ("entity_updates", 0, DropCause.INVARIANT, InvariantCode.MOMENTARY_CONDITION)
    ]
    assert trimmed(diagnostics) == []
    (event,) = events(diagnostics, ProposalItemDropped)
    assert "lächelt" not in str(event.log_fields())


@pytest.mark.parametrize(
    "item",
    [
        CandidateEntityUpdate(
            "e1", added_conditions=(momentary("lächelt"),), ended_conditions=("blind",)
        ),
        CandidateEntityUpdate(
            "e1", added_conditions=(momentary("lächelt"),), aliases=("Meister Brin",)
        ),
    ],
    ids=["ends one", "names a new alias"],
)
def test_an_update_that_still_says_something_is_kept(item) -> None:
    changes, _ = approve(updates(item))

    assert changes.dropped == ()
    assert len(changes.operations) == 1


def test_a_momentary_condition_does_not_replace_a_lasting_one_of_that_name() -> None:
    _, state = approve(
        updates(
            CandidateEntityUpdate(
                "e1",
                added_conditions=(momentary("verletzt"),),
                aliases=("Meister Brin",),
            )
        )
    )

    assert conditions_of(state)[0] == ("verletzt", "am Arm")


def test_an_update_that_was_empty_from_the_start_stays_approved() -> None:
    changes, state = approve(updates(CandidateEntityUpdate("e1")))

    assert changes.dropped == ()
    assert state == world()


def test_an_unknown_ended_condition_is_passed_over_and_reported() -> None:
    diagnostics = FakeDiagnosticsLog()

    changes, state = approve(
        updates(CandidateEntityUpdate("e1", ended_conditions=("Geheimnis", "blind"))),
        diagnostics=diagnostics,
    )

    assert changes.dropped == ()
    assert conditions_of(state) == [("verletzt", "am Arm")]
    assert trimmed(diagnostics) == [("entity_updates", 0, InvariantCode.CONDITION_UNKNOWN, 1)]
    (event,) = events(diagnostics, ProposalItemTrimmed)
    assert "Geheimnis" not in str(event.log_fields())


def test_a_new_entity_keeps_only_its_lasting_conditions() -> None:
    diagnostics = FakeDiagnosticsLog()

    changes, state = approve(
        TurnChangeCandidate(
            new_entities=(
                CandidateEntity(
                    "ne1",
                    EntityKind.CHARACTER,
                    "Senna",
                    conditions=(momentary("kniet"),),
                ),
                CandidateEntity(
                    "ne2",
                    EntityKind.LOCATION,
                    "Ruine",
                    conditions=(momentary("staubt"), lasting("zerstört")),
                ),
            )
        ),
        diagnostics=diagnostics,
    )

    created = {e.label: e for e in state.entities}
    assert created["Senna"].conditions == ()
    assert [c.name for c in created["Ruine"].conditions] == ["zerstört"]
    assert changes.dropped == ()
    assert trimmed(diagnostics) == [
        ("new_entities", 0, InvariantCode.MOMENTARY_CONDITION, 1),
        ("new_entities", 1, InvariantCode.MOMENTARY_CONDITION, 1),
    ]


def test_a_dropped_entry_is_not_reported_as_trimmed_too() -> None:
    diagnostics = FakeDiagnosticsLog()

    approve(
        TurnChangeCandidate(
            new_entities=(
                CandidateEntity(
                    "ne1", EntityKind.CHARACTER, "Brin", conditions=(momentary("kniet"),)
                ),
            )
        ),
        diagnostics=diagnostics,
    )

    assert trimmed(diagnostics) == []


def test_the_game_start_discards_momentary_conditions() -> None:
    diagnostics = FakeDiagnosticsLog()

    result = ApproveInitialWorld(diagnostics=diagnostics).apply(
        ApproveInitialWorldRequest(
            WorldInitializationCandidate(
                entities=(
                    CandidateEntity(
                        "a",
                        EntityKind.CHARACTER,
                        "Senna",
                        conditions=(momentary("kniet"), lasting("lahm")),
                    ),
                )
            )
        )
    )

    assert [c.name for c in result.data.entities[0].conditions] == ["lahm"]
    (event,) = events(diagnostics, ProposalItemTrimmed)
    assert event.proposal is ProposalOrigin.INITIAL_WORLD
