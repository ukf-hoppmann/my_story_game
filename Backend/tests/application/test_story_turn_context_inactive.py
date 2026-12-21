"""Inactive facts and entities never reach the prompt context of a turn."""

from __future__ import annotations

from dataclasses import replace

from story_game.application import Success
from story_game.application.story_turn_context import (
    SelectStoryTurnContextRequest,
    build_story_turn_context_selection,
)
from story_game.application.story_turn_context_models import SelectionBudget
from story_game.domain import (
    DeactivateEntity,
    DeactivateFact,
    StorySequence,
)
from tests.application import turn_context_world as w
from tests.ids import sid

AT = StorySequence(2)


def select(player_input: str, *operations):
    state = w.game_state((w.TAVERN,))
    world = state.world
    for operation in operations:
        world = world.apply_operation(operation)
    result = build_story_turn_context_selection(SelectionBudget()).apply(
        SelectStoryTurnContextRequest(
            replace(state, world=world), (w.MAREN,), player_input
        )
    )
    assert isinstance(result, Success), result
    return result.data


def ids(items) -> set:
    return {item.id for item in items}


def test_an_inactive_entity_is_not_selected_although_it_is_named() -> None:
    active = select("Ich ziehe das Silberschwert.")
    context = select(
        "Ich ziehe das Silberschwert.", DeactivateEntity(w.SWORD, AT)
    )

    assert w.SWORD in ids(active.entities)
    assert w.SWORD not in ids(context.entities)
    assert all(
        w.SWORD not in (link.source_id, link.target_id) for link in context.links
    )


def test_an_inactive_entity_does_not_bring_in_its_neighbours() -> None:
    context = select("Ich warte.", DeactivateEntity(w.WIRT, AT))

    assert w.WIRT not in ids(context.entities)
    assert sid("f-wirt-secret") not in ids(context.facts)
    assert sid("f-wirt-plot") not in ids(context.facts)
    assert context.knowledge == ()


def test_an_inactive_fact_is_not_selected_but_its_siblings_are() -> None:
    context = select(
        "Ich frage den Wirt.", DeactivateFact(sid("f-wirt-plot"), AT)
    )

    assert sid("f-wirt-plot") not in ids(context.facts)
    assert sid("f-wirt-secret") in ids(context.facts)
    assert sid("f-global") in ids(context.facts)


def test_a_goal_does_not_pull_an_inactive_entity_into_the_context() -> None:
    context = select("Ich spreche mit Alma.", DeactivateEntity(w.GUILD, AT))

    assert w.ALMA in ids(context.entities)
    assert w.GUILD not in ids(context.entities)
