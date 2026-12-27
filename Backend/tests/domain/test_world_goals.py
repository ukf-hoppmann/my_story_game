from __future__ import annotations

import pytest

import story_game.domain as domain
from tests.ids import sid


def test_world_state_owns_main_and_side_goals() -> None:
    assert hasattr(domain, "GoalKind"), "Goals must distinguish main and side goals"
    goal = domain.Goal(
        id=sid("find-sword"),
        kind=domain.GoalKind.MAIN,
        title="Finde das magische Schwert",
        description="Almas muss das Schwert im Dungeon finden.",
        status=domain.GoalStatus.OPEN,
        owner_entity_ids=(sid("almas"),),
    )
    world = domain.WorldState(
        entities=(
            domain.WorldEntity(
                sid("almas"),
                domain.EntityKind.CHARACTER,
                "Almas",
                actor=domain.ActorProfile(domain.ActorRole.PLAYER),
            ),
            domain.WorldEntity(
                sid("magic-sword"), domain.EntityKind.ITEM, "Magisches Schwert"
            ),
        ),
        goals=(goal,),
    )

    assert world.goal(goal.id) == goal


def test_world_state_rejects_goal_references_to_unknown_entities() -> None:
    assert hasattr(domain, "GoalKind")
    goal = domain.Goal(
        id=sid("find-sword"),
        kind=domain.GoalKind.MAIN,
        title="Finde das magische Schwert",
        description="Das Schwert muss gefunden werden.",
        owner_entity_ids=(sid("missing"),),
    )

    with pytest.raises(domain.InvalidReferenceError):
        domain.WorldState(goals=(goal,))


def _character(name: str, role: domain.ActorRole = domain.ActorRole.PLAYER) -> domain.WorldEntity:
    return domain.WorldEntity(
        sid(name), domain.EntityKind.CHARACTER, name, actor=domain.ActorProfile(role)
    )


def _goal(name: str = "quest", **changes: object) -> domain.Goal:
    values: dict[str, object] = {
        "id": sid(name),
        "kind": domain.GoalKind.MAIN,
        "title": "Titel",
        "description": "Beschreibung",
    }
    values.update(changes)
    return domain.Goal(**values)


def test_a_goal_belongs_to_no_one_or_to_several_player_characters() -> None:
    shared = _goal(owner_entity_ids=(sid("a"), sid("b")))
    unowned = _goal("side", kind=domain.GoalKind.SIDE)

    world = domain.WorldState(
        entities=(_character("a"), _character("b")), goals=(shared, unowned)
    )

    assert world.goals == (shared, unowned)


@pytest.mark.parametrize(
    "owner",
    [
        _character("x", domain.ActorRole.NPC),
        _character("x", domain.ActorRole.NEUTRAL),
        domain.WorldEntity(sid("x"), domain.EntityKind.ITEM, "Schwert"),
    ],
)
def test_only_a_player_character_can_own_a_goal(owner: domain.WorldEntity) -> None:
    with pytest.raises(domain.ValidationError) as error:
        domain.WorldState(entities=(owner,), goals=(_goal(owner_entity_ids=(owner.id,)),))

    assert error.value.code is domain.InvariantCode.GOAL_OWNER_NOT_PLAYER


@pytest.mark.parametrize(
    "status",
    [domain.GoalStatus.COMPLETED, domain.GoalStatus.FAILED, domain.GoalStatus.ABANDONED],
)
def test_an_ended_goal_has_an_end_not_before_its_start(status: domain.GoalStatus) -> None:
    goal = _goal(
        status=status,
        started_at=domain.StorySequence(3),
        ended_at=domain.StorySequence(3),
    )
    assert goal.ended_at == domain.StorySequence(3)
    assert _goal(status=status, ended_at=domain.StorySequence(1)).started_at is None


@pytest.mark.parametrize(
    "changes",
    [
        {"status": domain.GoalStatus.COMPLETED},
        {"ended_at": domain.StorySequence(2)},
        {
            "status": domain.GoalStatus.FAILED,
            "started_at": domain.StorySequence(3),
            "ended_at": domain.StorySequence(2),
        },
    ],
)
def test_the_period_of_a_goal_must_match_its_status(changes: dict[str, object]) -> None:
    with pytest.raises(domain.ValidationError) as error:
        _goal(**changes)

    assert error.value.code is domain.InvariantCode.GOAL_PERIOD_INVALID


def test_only_one_main_quest_is_open_at_a_time() -> None:
    ended = _goal("old", status=domain.GoalStatus.ABANDONED, ended_at=domain.StorySequence(1))
    side = _goal("side", kind=domain.GoalKind.SIDE)
    domain.WorldState(goals=(ended, side, _goal()))

    with pytest.raises(domain.ValidationError) as error:
        domain.WorldState(goals=(_goal(), _goal("second")))

    assert error.value.code is domain.InvariantCode.GOAL_MAIN_ALREADY_OPEN
