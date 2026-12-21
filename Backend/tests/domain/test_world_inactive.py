"""Facts and entities can leave the active world and stay as history."""

from __future__ import annotations

import pytest

from story_game.domain import (
    ActorProfile,
    ActorRole,
    DeactivateEntity,
    DeactivateFact,
    EntityKind,
    EntityLink,
    Fact,
    InvalidReferenceError,
    InvariantCode,
    KnowledgeEntry,
    ReactivateEntity,
    ReactivateFact,
    RelationKind,
    StorySequence,
    ValidationError,
    WorldEntity,
    WorldState,
)
from tests.ids import sid

MARA = WorldEntity(
    sid("mara"), EntityKind.CHARACTER, "Mara", actor=ActorProfile(ActorRole.PLAYER)
)
KEY = WorldEntity(sid("key"), EntityKind.ITEM, "Schlüssel")
HARBOR = WorldEntity(sid("harbor"), EntityKind.LOCATION, "Hafen")
FACT = Fact(sid("f1"), "Der Schlüssel öffnet die Truhe.", subject_id=KEY.id)
OWNS = EntityLink(sid("owns"), MARA.id, KEY.id, RelationKind.POSSESSES)
TURN_3 = StorySequence(3)


def _world() -> WorldState:
    return WorldState(
        entities=(MARA, KEY, HARBOR),
        links=(OWNS,),
        facts=(FACT,),
        knowledge=(KnowledgeEntry(MARA.id, FACT.id, StorySequence(1)),),
        scene_location_ids=(HARBOR.id,),
    )


def test_new_entries_are_active() -> None:
    assert KEY.inactive_at is None
    assert FACT.inactive_at is None


def test_deactivating_a_fact_keeps_it_as_history() -> None:
    world = _world().apply_operation(DeactivateFact(FACT.id, TURN_3))

    assert world.fact(FACT.id).inactive_at == TURN_3
    assert world.facts != ()
    assert world.active_facts == ()
    assert world.knowledge != ()
    assert world.active_knowledge == ()


def test_deactivating_an_entity_hides_what_hangs_on_it() -> None:
    world = _world().apply_operation(DeactivateEntity(KEY.id, TURN_3))

    assert world.entity(KEY.id).inactive_at == TURN_3
    assert KEY.id not in {item.id for item in world.active_entities}
    assert world.links == (OWNS,)
    assert world.active_links == ()
    assert world.inventory(MARA.id) == ()
    assert world.active_facts == ()


def test_reactivating_restores_the_active_view() -> None:
    world = (
        _world()
        .apply_operation(DeactivateEntity(KEY.id, TURN_3))
        .apply_operation(ReactivateEntity(KEY.id))
        .apply_operation(DeactivateFact(FACT.id, TURN_3))
        .apply_operation(ReactivateFact(FACT.id))
    )

    assert world == _world()
    assert world.active_links == (OWNS,)


@pytest.mark.parametrize(
    ("operation", "code", "subject"),
    [
        (DeactivateFact(FACT.id, TURN_3), InvariantCode.ALREADY_INACTIVE, FACT.id),
        (ReactivateFact(sid("f1")), InvariantCode.NOT_INACTIVE, FACT.id),
        (DeactivateEntity(KEY.id, TURN_3), InvariantCode.ALREADY_INACTIVE, KEY.id),
        (ReactivateEntity(KEY.id), InvariantCode.NOT_INACTIVE, KEY.id),
    ],
)
def test_repeating_a_status_change_is_rejected(operation, code, subject) -> None:
    start = _world()
    if isinstance(operation, DeactivateFact):
        start = start.apply_operation(DeactivateFact(FACT.id, StorySequence(2)))
    if isinstance(operation, DeactivateEntity):
        start = start.apply_operation(DeactivateEntity(KEY.id, StorySequence(2)))

    with pytest.raises(ValidationError) as caught:
        start.apply_operation(operation)

    assert caught.value.code is code
    assert caught.value.subject_id == subject
    if isinstance(operation, DeactivateFact):
        assert start.fact(FACT.id).inactive_at == StorySequence(2)


@pytest.mark.parametrize(
    "operation",
    [
        DeactivateFact(sid("missing"), TURN_3),
        ReactivateFact(sid("missing")),
        DeactivateEntity(sid("missing"), TURN_3),
        ReactivateEntity(sid("missing")),
    ],
)
def test_unknown_targets_are_rejected(operation) -> None:
    with pytest.raises(InvalidReferenceError):
        _world().apply_operation(operation)


def test_a_scene_location_cannot_be_deactivated() -> None:
    with pytest.raises(ValidationError) as caught:
        _world().apply_operation(DeactivateEntity(HARBOR.id, TURN_3))

    assert caught.value.code is InvariantCode.SCENE_LOCATION_INACTIVE
    assert caught.value.subject_id == HARBOR.id


def test_a_scene_cannot_point_at_an_inactive_location() -> None:
    world = WorldState(
        entities=(HARBOR,), scene_location_ids=()
    ).apply_operation(DeactivateEntity(HARBOR.id, TURN_3))

    with pytest.raises(ValidationError) as caught:
        world.set_scene_locations((HARBOR.id,))

    assert caught.value.code is InvariantCode.SCENE_LOCATION_INACTIVE


def _inactive_key_world() -> WorldState:
    return WorldState(entities=(MARA, KEY, HARBOR)).apply_operation(
        DeactivateEntity(KEY.id, TURN_3)
    )


@pytest.mark.parametrize(
    "act",
    [
        lambda world: world.add_link(OWNS),
        lambda world: world.add_fact(FACT),
        lambda world: world.update_entity(
            WorldEntity(KEY.id, EntityKind.ITEM, "Schlüssel", description="rostig")
        ),
    ],
)
def test_new_references_to_inactive_entities_are_rejected(act) -> None:
    with pytest.raises(ValidationError) as caught:
        act(_inactive_key_world())

    assert caught.value.code is InvariantCode.INACTIVE_REFERENCED
    assert caught.value.subject_id == KEY.id


def test_knowledge_of_an_inactive_fact_is_rejected() -> None:
    world = WorldState(entities=(MARA,), facts=(Fact(sid("f2"), "Es regnet."),))
    world = world.apply_operation(DeactivateFact(sid("f2"), TURN_3))

    with pytest.raises(ValidationError) as caught:
        world.add_knowledge(KnowledgeEntry(MARA.id, sid("f2"), TURN_3))

    assert caught.value.code is InvariantCode.INACTIVE_REFERENCED
    assert caught.value.subject_id == sid("f2")
