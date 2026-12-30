"""Conditions in the shared approval: single ones are added and ended (TASK-101)."""

from __future__ import annotations

from itertools import count

from story_game.application.world_approval.build_approve_world_changes import (
    build_approve_world_changes,
)
from story_game.application.world_approval.approve_initial_world import (
    ApproveInitialWorldRequest,
    build_approve_initial_world,
)
from story_game.application.world_approval.approve_world_changes import (
    ApproveWorldChangesRequest,
)
from story_game.application.diagnostics import (
    CleanCause,
    ProposalApproved,
    ProposalItemCleaned,
    ProposalItemDropped,
    ProposalOrigin,
)
from story_game.application.llm import (
    CandidateCondition,
    CandidateEntity,
    CandidateEntityUpdate,
    CandidateLifetime,
    TurnChangeCandidate,
)
from story_game.domain import (
    Condition,
    CreateEntity,
    EntityKind,
    UpdateEntity,
    WorldEntity,
    WorldState,
)
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.ids import sid
from tests.helpers.opening_candidate import opening_candidate

LINA = sid("lina")
ARM = Condition("gebrochener Arm")


def world() -> WorldState:
    return WorldState(
        entities=(
            WorldEntity(
                id=LINA,
                kind=EntityKind.CREATURE,
                label="Lina",
                description="Eine alte Füchsin.",
                conditions=(ARM,),
            ),
        )
    )


def lasting(name: str) -> CandidateCondition:
    return CandidateCondition(name)


def momentary(name: str) -> CandidateCondition:
    return CandidateCondition(name, CandidateLifetime.MOMENTARY)


def update(**changes) -> CandidateEntityUpdate:
    return CandidateEntityUpdate("e1", **changes)


def approve(*updates, new_entities=()):
    numbers = count(1)
    diagnostics = FakeDiagnosticsLog()
    changes = build_approve_world_changes(
        lambda: sid(f"id-{next(numbers)}"), diagnostics
    ).apply(
        ApproveWorldChangesRequest(
            world=world(),
            candidate=TurnChangeCandidate(
                new_entities=tuple(new_entities), entity_updates=updates
            ),
            origin=ProposalOrigin.TURN,
            entity_handles={"e1": LINA},
        )
    ).data
    return changes, diagnostics


def result_of(changes) -> WorldState:
    state = world()
    for item in changes.operations:
        state = state.apply_operation(item.operation)
    return state


def cleaned(diagnostics) -> list[tuple]:
    return [
        (e.area, e.index, e.cause, e.count)
        for e in diagnostics.recorded
        if isinstance(e, ProposalItemCleaned)
    ]


def test_an_injury_survives_an_update_that_does_not_name_it() -> None:
    changes, _ = approve(update(new_conditions=(lasting("gefesselt"),)))

    after = result_of(changes).entity(LINA)
    assert [c.name for c in after.conditions] == ["gebrochener Arm", "gefesselt"]
    assert after.description == "Eine alte Füchsin."


def test_an_injury_ends_only_through_ended_conditions() -> None:
    changes, diagnostics = approve(update(ended_conditions=("Gebrochener Arm.",)))

    assert result_of(changes).entity(LINA).conditions == ()
    assert cleaned(diagnostics) == []


def test_a_momentary_condition_of_an_update_is_not_stored_and_reported() -> None:
    changes, diagnostics = approve(
        update(new_conditions=(momentary("lächelt"), lasting("gefesselt")))
    )

    assert [c.name for c in result_of(changes).entity(LINA).conditions] == [
        "gebrochener Arm",
        "gefesselt",
    ]
    assert cleaned(diagnostics) == [
        ("entity_updates", 0, CleanCause.MOMENTARY_CONDITION, 1)
    ]


def test_an_update_of_which_nothing_is_left_is_no_operation_and_not_dropped() -> None:
    changes, diagnostics = approve(
        update(new_conditions=(momentary("lächelt"), lasting("Gebrochener Arm")))
    )

    assert changes.operations == ()
    assert changes.dropped == ()
    assert not [e for e in diagnostics.recorded if isinstance(e, ProposalItemDropped)]
    (summary,) = [e for e in diagnostics.recorded if isinstance(e, ProposalApproved)]
    assert (summary.approved, summary.dropped) == (1, 0)


def test_an_empty_update_yields_nothing() -> None:
    changes, diagnostics = approve(update())

    assert (changes.operations, changes.dropped, cleaned(diagnostics)) == ((), (), [])


def test_ending_an_unknown_condition_is_reported_and_changes_nothing() -> None:
    changes, diagnostics = approve(update(ended_conditions=("vergiftet",)))

    assert changes.operations == ()
    assert cleaned(diagnostics) == [
        ("entity_updates", 0, CleanCause.UNKNOWN_CONDITION, 1)
    ]


def test_the_report_of_a_cleaned_item_carries_no_model_text() -> None:
    _, diagnostics = approve(update(ended_conditions=("vergiftet",)))

    (event,) = [e for e in diagnostics.recorded if isinstance(e, ProposalItemCleaned)]
    assert "vergiftet" not in str(event.log_fields())
    assert any("vergiftet" in str(entry) for entry in diagnostics.contents)


def test_several_updates_of_one_entity_work_together() -> None:
    changes, _ = approve(
        update(new_conditions=(lasting("gefesselt"),)),
        update(ended_conditions=("gebrochener Arm",)),
        update(new_conditions=(lasting("blind"),)),
    )

    assert [c.name for c in result_of(changes).entity(LINA).conditions] == [
        "gefesselt",
        "blind",
    ]


def test_a_later_update_can_end_what_an_earlier_one_added() -> None:
    changes, diagnostics = approve(
        update(new_conditions=(lasting("gefesselt"),)),
        update(ended_conditions=("gefesselt",)),
    )

    assert result_of(changes).entity(LINA).conditions == (ARM,)
    assert cleaned(diagnostics) == []


def test_a_new_entity_keeps_only_lasting_conditions_once() -> None:
    changes, diagnostics = approve(
        new_entities=(
            CandidateEntity(
                "n1",
                EntityKind.CREATURE,
                "Ottilie",
                "Eine graue Stute.",
                (lasting("blind"), momentary("lehnt am Tisch"), lasting("Blind")),
            ),
        )
    )

    (operation,) = [item.operation for item in changes.operations]
    assert isinstance(operation, CreateEntity)
    assert operation.entity.description == "Eine graue Stute."
    assert operation.entity.conditions == (Condition("blind"),)
    assert cleaned(diagnostics) == [
        ("new_entities", 0, CleanCause.MOMENTARY_CONDITION, 1)
    ]


def test_a_dropped_item_is_not_also_reported_as_cleaned() -> None:
    _, diagnostics = approve(
        new_entities=(
            CandidateEntity(
                "n1", EntityKind.CREATURE, "Lina", conditions=(momentary("döst"),)
            ),
        )
    )

    assert cleaned(diagnostics) == []


def test_the_game_start_stores_no_momentary_condition() -> None:
    diagnostics = FakeDiagnosticsLog()

    state = (
        build_approve_initial_world(diagnostics=diagnostics)
        .apply(
            ApproveInitialWorldRequest(
                opening_candidate(
                    entities=(
                        CandidateEntity(
                            "a",
                            EntityKind.CHARACTER,
                            "Ottilie",
                            conditions=(momentary("umarmt jemanden"), lasting("blind")),
                        ),
                    )
                )
            )
        )
        .data
    )

    assert [c.name for c in state.entities[0].conditions] == ["blind"]
    (event,) = [e for e in diagnostics.recorded if isinstance(e, ProposalItemCleaned)]
    assert event.proposal is ProposalOrigin.INITIAL_WORLD


def test_an_update_never_writes_the_description() -> None:
    changes, _ = approve(update(new_conditions=(lasting("gefesselt"),), aliases=("Fuchs",)))

    for item in changes.operations:
        assert isinstance(item.operation, UpdateEntity)
        assert item.operation.entity.description == "Eine alte Füchsin."
