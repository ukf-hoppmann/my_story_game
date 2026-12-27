from __future__ import annotations

from story_game.application.diagnostics import DropCause
from story_game.application.world_approval.approval_data import (
    Item,
    SceneEntry,
    Unit,
)
from story_game.application.world_approval.apply_changes import (
    ApplyChanges,
    ApplyChangesRequest,
)
from story_game.application.world_approval.find_equal_entry import FindEqualEntry
from story_game.application.world_approval.scene_fact_expiry import (
    SceneFactExpiryPolicy,
)
from story_game.domain import (
    AddFact,
    AddLink,
    CreateEntity,
    EntityKind,
    EntityLink,
    Fact,
    FactLifetime,
    RelationKind,
    SetSceneLocations,
    StorySequence,
    WorldEntity,
    WorldState,
)
from tests.ids import sid


def _location(name):
    return WorldEntity(id=sid(name), kind=EntityKind.LOCATION, label=name)


WOLF = WorldEntity(id=sid("wolf"), kind=EntityKind.CREATURE, label="Wolf")
WORLD = WorldState(
    entities=(WOLF, _location("hall"), _location("yard")),
    facts=(Fact(sid("fire"), "Es brennt.", lifetime=FactLifetime.SCENE),),
    scene_location_ids=(sid("hall"),),
)


def _unit(area, index, operation, needs=()):
    return Unit((Item((area, index), operation, None, needs),))


def _place(index, location):
    link = EntityLink(sid(f"l{index}"), WOLF.id, sid(location), RelationKind.LOCATED_IN)
    return _unit("added_links", index, AddLink(link))


def _apply(units, scene=(), rules=None, sequence=None):
    equal, expiry = rules or (FindEqualEntry(), SceneFactExpiryPolicy())
    return ApplyChanges(equal, expiry, None, None, None).apply(
        ApplyChangesRequest(
            WORLD, WORLD, (), tuple(units), tuple(scene), {}, sequence=sequence
        )
    ).data


def _causes(applied):
    return {key: drop.cause for key, drop in applied.drops.items()}


def _yard_scene():
    item = Item(("scene", 0), SetSceneLocations((sid("yard"),)), None)
    return (SceneEntry(sid("yard"), item),)


def test_two_contradicting_items_both_fall() -> None:
    applied = _apply([_place(0, "hall"), _place(1, "yard")])

    assert applied.operations == ()
    assert _causes(applied) == {
        ("added_links", 0): DropCause.CONFLICT,
        ("added_links", 1): DropCause.CONFLICT,
    }


def test_what_needs_a_failed_entity_falls_with_it() -> None:
    twin = CreateEntity(_location("hall"))
    fact = AddFact(Fact(sid("f2"), "Leer.", subject_id=sid("hall")))

    applied = _apply(
        [_unit("new_entities", 0, twin), _unit("added_facts", 0, fact, (sid("hall"),))]
    )

    assert _causes(applied) == {
        ("new_entities", 0): DropCause.INVARIANT,
        ("added_facts", 0): DropCause.DEPENDENCY,
    }


def test_an_equal_entry_is_left_out_only_with_the_rule() -> None:
    unit = _unit("added_facts", 0, AddFact(Fact(sid("f2"), "Es brennt.", lifetime=FactLifetime.SCENE)))

    with_rule = _apply([unit])
    without = _apply([unit], rules=(None, None))

    assert _causes(with_rule) == {("added_facts", 0): DropCause.DUPLICATE}
    assert without.drops == {}
    assert len(without.operations) == 1


def test_scene_facts_expire_only_with_the_rule() -> None:
    turn = StorySequence(3)

    with_rule = _apply([], _yard_scene(), sequence=turn)
    without = _apply([], _yard_scene(), rules=(FindEqualEntry(), None), sequence=turn)

    assert [op.fact_id for op in with_rule.expired] == [sid("fire")]
    assert without.expired == ()
    assert [o.operation for o in without.operations] == [
        SetSceneLocations((sid("yard"),))
    ]
