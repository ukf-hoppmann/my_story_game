from __future__ import annotations

from story_game.application.diagnostics import DropCause
from story_game.application.world_approval.approval_data import Item
from story_game.application.world_approval.group_changes import (
    GroupChanges,
    GroupChangesRequest,
)
from story_game.application.world_approval.keep_last_location import KeepLastLocation
from story_game.domain import (
    AddLink,
    EntityKind,
    EntityLink,
    RelationKind,
    RemoveLink,
    WorldEntity,
    WorldState,
)
from tests.ids import sid


def _entity(name, kind):
    return WorldEntity(id=sid(name), kind=kind, label=name)


HERE = EntityLink(sid("old"), sid("wolf"), sid("hall"), RelationKind.LOCATED_IN)
WORLD = WorldState(
    entities=(
        _entity("wolf", EntityKind.CREATURE),
        _entity("hall", EntityKind.LOCATION),
        _entity("yard", EntityKind.LOCATION),
    ),
    links=(HERE,),
)
REMOVAL = Item(("removed_links", 0), RemoveLink(HERE.id), None)
THERE = EntityLink(sid("new"), sid("wolf"), sid("yard"), RelationKind.LOCATED_IN)
ADDITION = Item(("added_links", 0), AddLink(THERE), None)
ENDS = {("added_links", 0): (sid("wolf"), RelationKind.LOCATED_IN, sid("yard"))}


def _group(items, attempts=None, rule=KeepLastLocation()):
    return GroupChanges(rule).apply(
        GroupChangesRequest(WORLD, tuple(items), attempts or {}, {})
    ).data


def test_a_move_is_one_unit() -> None:
    grouped = _group([ADDITION, REMOVAL], ENDS)

    assert [unit.items for unit in grouped.units] == [(REMOVAL, ADDITION)]


def test_the_old_place_stays_when_the_new_one_could_not_be_built() -> None:
    grouped = _group([REMOVAL], ENDS)

    assert grouped.units == ()
    drop = grouped.drops[REMOVAL.key]
    assert (drop.cause, drop.dependency) == (DropCause.PAIR, ADDITION.key)


def test_a_being_loses_its_place_only_without_the_rule() -> None:
    with_rule = _group([REMOVAL])
    without = _group([REMOVAL], rule=None)

    assert with_rule.drops[REMOVAL.key].cause is DropCause.LOCATION_WITHOUT_SUCCESSOR
    assert [unit.items for unit in without.units] == [(REMOVAL,)]
    assert without.drops == {}
