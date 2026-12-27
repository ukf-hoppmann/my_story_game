"""Open goals in the story request: selection, line format and instruction (TASK-131)."""

from __future__ import annotations

from dataclasses import replace

from story_game.application import Success
from story_game.application.generate_story import GenerateStoryRequest
from story_game.application.story_turn_context import (
    SelectStoryTurnContextRequest,
    build_story_turn_context_selection,
)
from tests.application import turn_context_world as w
from tests.application.test_generate_story import RecordingGenerator, operation

_WORLD_WITHOUT_GOALS = """\
[scene]
Wirtshaus (location)

[entities]
Maren (character) — Spielerfigur
Bertram (character) — auch genannt: der Wirt
Wirtshaus (location)
Silberschwert (item)
Öllampe (item)

[relations]
Maren located_in Wirtshaus
Bertram located_in Wirtshaus
Maren possesses Silberschwert
Wirtshaus contains Öllampe

[facts]
Wirtshaus: Im Wirtshaus brennt ein Feuer.
Bertram: Bertram kennt den Geheimgang.
Bertram: Bertram wird die Gruppe verraten.
Der Winter kommt früh in diesem Jahr.

[knowledge]
Bertram weiß seit Zug 1 von einer der genannten Tatsachen

[rules]
Silber verletzt Geister."""


def prepared_request(state, player_input="Ich frage den Wirt."):
    selected = build_story_turn_context_selection().apply(
        SelectStoryTurnContextRequest(state, (w.MAREN,), player_input)
    )
    assert isinstance(selected, Success), selected
    generator = RecordingGenerator()
    result = operation(generator).apply(
        GenerateStoryRequest(selected.data, state.configuration, player_input)
    )
    assert isinstance(result, Success), result
    return generator.call.request


def state_with(*goals, quests_enabled=True):
    state = w.game_state((w.TAVERN,), "Du betrittst den Raum.")
    return replace(
        state,
        world=replace(state.world, goals=goals),
        configuration=replace(state.configuration, quests_enabled=quests_enabled),
    )


def test_a_game_without_goals_gets_the_same_prompt_as_before() -> None:
    prepared = prepared_request(state_with())

    assert prepared.world_state == _WORLD_WITHOUT_GOALS
    assert len(prepared.system_prompts) == 5


def test_an_open_quest_is_in_the_prompt_though_nothing_names_its_owner() -> None:
    quest = replace(w.goals()[0], owner_entity_ids=(w.BRUDER,))

    prepared = prepared_request(state_with(quest), "Ich warte.")

    assert "Finde den Geheimgang" in prepared.world_state
    assert "Jonas (character)" in prepared.world_state


def test_an_ended_goal_is_never_in_the_prompt() -> None:
    prepared = prepared_request(state_with(w.goals()[1]))

    assert "[goals]" not in prepared.world_state


def test_without_quests_no_goal_is_in_the_prompt() -> None:
    prepared = prepared_request(state_with(w.goals()[0], quests_enabled=False))

    assert prepared.world_state == _WORLD_WITHOUT_GOALS
