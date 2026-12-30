"""What the tidying call may be asked about (TASK-096)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from story_game.application import Success
from story_game.application.resolve_mentioned_entities import ResolveMentionedEntities
from story_game.application.world_tidying.select_tidy_candidates import (
    SelectTidyCandidates,
    SelectTidyCandidatesRequest,
)
from story_game.domain import (
    EntityLink,
    Fact,
    FactLifetime,
    RelationKind,
    StorySequence,
    WorldState,
)
from tests.application.whereabouts_world import CHEST, COIN, CUP, DAGGER, JORIN, tavern
from tests.ids import sid

NOW = 20


def world_with(*facts: Fact, since: int | None = None) -> WorldState:
    """The tavern; every item active since ``since``."""
    world = tavern()
    number = None if since is None else StorySequence(since)
    return replace(
        world,
        entities=tuple(replace(e, active_since=number) for e in world.entities),
        facts=facts,
    )


def fact(name: str = "f", since: int | None = None, **more) -> Fact:
    number = None if since is None else StorySequence(since)
    return Fact(sid(name), "Jorin schuldet Geld.", active_since=number, **more)


def select(world: WorldState, narration: str = "Es regnet.", now: int = NOW):
    result = SelectTidyCandidates(ResolveMentionedEntities()).apply(
        SelectTidyCandidatesRequest(world, StorySequence(now), narration)
    )
    assert isinstance(result, Success)
    return result.data


def items(world: WorldState, **more) -> set:
    return {item.id for item in select(world, **more).items}


def facts(world: WorldState, **more) -> set:
    return {item.id for item in select(world, **more).facts}


@pytest.mark.parametrize(("since", "offered"), [(NOW - 9, False), (NOW - 10, True)])
def test_a_fact_is_offered_after_ten_turns(since, offered) -> None:
    assert (facts(world_with(fact(since=since))) == {sid("f")}) is offered


@pytest.mark.parametrize(("since", "offered"), [(NOW - 4, False), (NOW - 5, True)])
def test_an_item_is_offered_after_five_turns(since, offered) -> None:
    assert (CUP in items(world_with(since=since))) is offered


def test_without_a_number_an_entry_is_old() -> None:
    world = world_with(fact())

    assert facts(world) == {sid("f")}
    assert items(world) >= {CUP, DAGGER, COIN}


def test_a_returned_entry_starts_its_grace_again() -> None:
    world = world_with(fact(since=1, inactive_at=StorySequence(3)))
    back = world.reactivate_fact(sid("f"), StorySequence(NOW - 1))

    assert facts(back) == set()


def test_scene_facts_and_inactive_entries_are_not_offered() -> None:
    world = world_with(
        fact("scene", lifetime=FactLifetime.SCENE),
        fact("gone", inactive_at=StorySequence(3)),
        fact("hidden", subject_id=CUP),
    )
    world = world.deactivate_entity(CUP, StorySequence(3))

    assert facts(world) == set()
    assert CUP not in items(world)


def test_only_items_are_offered() -> None:
    assert JORIN not in items(world_with())


def test_an_item_the_new_narration_names_is_not_offered() -> None:
    world = world_with()

    assert CUP not in items(world, narration="Du hebst den Becher.")
    assert DAGGER in items(world, narration="Du hebst den Becher.")


def test_an_item_that_still_holds_something_is_not_offered() -> None:
    world = world_with()

    assert CHEST not in items(world)
    assert COIN in items(world)


def test_an_item_whose_content_is_gone_is_offered() -> None:
    world = world_with().deactivate_entity(COIN, StorySequence(3))

    assert CHEST in items(world)


def test_a_small_world_may_offer_everything() -> None:
    world = world_with(fact())
    links = (
        EntityLink(sid("own"), JORIN, CUP, RelationKind.POSSESSES),
    )
    world = replace(world, links=links)

    assert facts(world) == {sid("f")}
    assert items(world) == {CUP, DAGGER, CHEST, COIN}


def test_nothing_to_offer_is_empty() -> None:
    assert select(world_with(fact(since=NOW), since=NOW)).is_empty
