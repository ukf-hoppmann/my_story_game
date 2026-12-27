"""Open goals in the story request: selection, line format and instruction (TASK-131)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from story_game.application import Success
from story_game.application.generate_story import GenerateStoryRequest
from story_game.application.story_turn_context import (
    SelectStoryTurnContextRequest,
    build_story_turn_context_selection,
)
from story_game.domain import GoalStage, GoalStageEntry, StorySequence
from story_game.infrastructure.llm import FilePromptPackageCatalog
from tests.application import turn_context_world as w
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.application.test_generate_story import (
    PROMPT_ROOT,
    RecordingGenerator,
    operation,
)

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


def _goal_lines(prepared) -> list[str]:
    return prepared.world_state.split("[goals]\n")[1].splitlines()


def test_a_goal_line_names_its_single_owner() -> None:
    prepared = prepared_request(state_with(w.goals()[0]))

    assert _goal_lines(prepared) == [
        "Finde den Geheimgang (Hauptquest von Maren) — "
        "Maren sucht den Geheimgang unter dem Wirtshaus."
    ]


def test_a_goal_line_names_every_owner_and_tells_the_kind() -> None:
    prepared = prepared_request(state_with(w.goals()[2]))

    assert _goal_lines(prepared) == [
        "Tritt der Gilde bei (Nebenquest von Alma, Jonas) — Alma kann Maren empfehlen."
    ]


def test_a_goal_without_an_owner_belongs_to_the_story() -> None:
    quest = replace(w.goals()[0], owner_entity_ids=())

    prepared = prepared_request(state_with(quest))

    assert _goal_lines(prepared)[0].startswith(
        "Finde den Geheimgang (Hauptquest der Geschichte) — "
    )


def test_an_owner_that_is_no_longer_active_is_not_named() -> None:
    state = state_with(w.goals()[2])
    entities = tuple(
        replace(entity, inactive_at=StorySequence(1))
        if entity.id == w.BRUDER
        else entity
        for entity in state.world.entities
    )
    links = tuple(item for item in state.world.links if item.source_id != w.BRUDER)
    state = replace(state, world=replace(state.world, entities=entities, links=links))

    prepared = prepared_request(state)

    assert _goal_lines(prepared)[0].startswith(
        "Tritt der Gilde bei (Nebenquest von Alma) — "
    )


def _instruction() -> str:
    return (
        FilePromptPackageCatalog(PROMPT_ROOT)
        .load("story.base", "1")
        .task("main_quest_narration")
        .text
    )


@pytest.mark.parametrize("player_input", ["Ich frage den Wirt.", None])
def test_an_open_main_quest_adds_its_instruction_after_the_directives(
    player_input: str | None,
) -> None:
    prepared = prepared_request(state_with(w.goals()[0]), player_input)

    assert len(prepared.system_prompts) == 6
    assert prepared.system_prompts[-1] == _instruction()


@pytest.mark.parametrize(
    "state",
    [
        state_with(),
        state_with(w.goals()[1]),
        state_with(w.goals()[2]),
        state_with(w.goals()[0], quests_enabled=False),
    ],
    ids=["no-goal", "ended", "only-side", "quests-off"],
)
def test_without_an_open_main_quest_there_is_no_instruction(state) -> None:
    prepared = prepared_request(state)

    assert _instruction() not in prepared.system_prompts
    assert len(prepared.system_prompts) == 5


@pytest.mark.parametrize(
    ("player_input", "expected"),
    [
        ("Ich warte.", ["story_generation", "main_quest_narration"]),
        (None, ["story_generation", "story_continuation", "main_quest_narration"]),
    ],
)
def test_the_prompt_origin_names_the_quest_instruction(player_input, expected) -> None:
    state = state_with(w.goals()[0])
    selected = build_story_turn_context_selection().apply(
        SelectStoryTurnContextRequest(state, (w.MAREN,), player_input)
    )
    diagnostics = FakeDiagnosticsLog()

    operation(diagnostics=diagnostics).apply(
        GenerateStoryRequest(selected.data, state.configuration, player_input)
    )

    fields = next(f for step, f in diagnostics.traced if step == "prompt_origin")
    assert [item.value for item in fields["prompt_ids"]] == expected


def _stage_part(*stages: GoalStage) -> str:
    quest = replace(w.goals()[0], stages=stages)
    (line,) = _goal_lines(prepared_request(state_with(quest)))
    return line.partition(" — Etappen: ")[2]


def test_a_goal_line_names_the_stages_with_what_is_counted() -> None:
    stages = (
        GoalStage(
            "Einen kleinen Auftrag erledigen",
            3,
            (GoalStageEntry("Zaun repariert", StorySequence(1)),),
        ),
        GoalStage("Einen großen Auftrag bekommen", 1),
    )

    assert _stage_part(*stages) == (
        "Einen kleinen Auftrag erledigen (1 von 3: Zaun repariert); "
        "Einen großen Auftrag bekommen (0 von 1)"
    )


def test_a_single_stage_with_a_larger_target_is_named_too() -> None:
    assert _stage_part(GoalStage("Ein Siegel finden", 3)) == (
        "Ein Siegel finden (0 von 3)"
    )


def test_a_simple_quest_keeps_its_line() -> None:
    assert _stage_part(GoalStage("Den Schatz finden")) == ""
