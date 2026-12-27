"""A turn without player input: the prompt package's instruction takes its place."""

from __future__ import annotations

from dataclasses import replace

from story_game.application import Success
from story_game.application.resolve_mentioned_entities import (
    ResolveMentionedEntities,
    ResolveMentionedEntitiesRequest,
)
from story_game.application.story_turn_context_models import SelectionPriority
from story_game.application.llm import SummarizedTurn
from story_game.application.story_prompt_sections import story_state_text
from story_game.application.story_turn_context import (
    SelectStoryTurnContextRequest,
    build_story_turn_context_selection,
)
from story_game.application.summarize_story import SummarizeStory, SummarizeStoryRequest
from story_game.application.llm import SummaryPromptSelectionResolver
from story_game.domain import StorySequence
from story_game.infrastructure.llm import FilePromptPackageCatalog
from tests.application import turn_context_world as w
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.application.test_generate_story import (
    PROMPT_ROOT,
    FixedConfigurationResolver,
    RecordingGenerator,
    operation,
    request,
)
from tests.application.test_play_story_turn import (
    FakeStore,
    FakeStoryPort,
    FakeSummaryPort,
    run_with,
    request as turn_request,
    workflow,
)


def _instruction() -> str:
    return FilePromptPackageCatalog(PROMPT_ROOT).load("story.base", "1").task(
        "story_continuation"
    ).text


def test_without_input_the_request_carries_the_continuation_instruction() -> None:
    generator = RecordingGenerator()

    result = operation(generator).apply(request(None))

    assert isinstance(result, Success), result
    prepared = generator.call.request
    assert prepared.user_prompt is None
    assert prepared.continuation_instruction == _instruction()
    # Task text, directives and configuration of story generation stay in force;
    # the world has an open main quest, so its instruction follows them.
    assert len(prepared.system_prompts) == 6
    assert _instruction() not in prepared.system_prompts
    assert "Eine raue, ressourcenarme" in prepared.configuration


def test_with_input_no_continuation_instruction_is_sent() -> None:
    generator = RecordingGenerator()

    operation(generator).apply(request("Ich warte."))

    assert generator.call.request.user_prompt == "Ich warte."
    assert generator.call.request.continuation_instruction is None


def test_the_prompt_origin_names_the_continuation_prompt() -> None:
    diagnostics = FakeDiagnosticsLog()

    operation(diagnostics=diagnostics).apply(request(None))

    fields = next(f for step, f in diagnostics.traced if step == "prompt_origin")
    assert [item.value for item in fields["prompt_ids"]] == [
        "story_generation",
        "story_continuation",
        "main_quest_narration",
    ]
    assert fields["continue_chars"] == len(_instruction())
    assert "input_chars" not in fields


def test_context_selection_without_input_reads_only_the_latest_narration() -> None:
    state = w.game_state((w.TAVERN,), "Bertram poliert einen Krug.")

    selected = build_story_turn_context_selection().apply(
        SelectStoryTurnContextRequest(state, (w.MAREN,), None)
    )
    mentioned = ResolveMentionedEntities().apply(
        ResolveMentionedEntitiesRequest(state.world, None, "Bertram poliert einen Krug.")
    )

    assert isinstance(selected, Success), selected
    assert isinstance(mentioned, Success), mentioned
    assert [item.priority for item in mentioned.data] == [SelectionPriority.RECENT_PROSE]


def test_an_earlier_turn_without_input_has_no_player_line() -> None:
    result = build_story_turn_context_selection().apply(
        SelectStoryTurnContextRequest(
            w.game_state((w.TAVERN,), "Erste Zeile.", inputs=(None,)), (w.MAREN,), "Ich warte."
        )
    )

    text = story_state_text(result.data)

    assert "Spieler:" not in text
    assert "Zug 1\nErzählung: Erste Zeile." in text


def test_a_turn_without_input_is_committed_with_none() -> None:
    story_port = FakeStoryPort()
    turns, store = workflow(story_port=story_port, player_input=None)

    result = turns.apply(turn_request())

    assert isinstance(result, Success), result
    assert store.committed.turn.player_input is None
    assert story_port.call.request.user_prompt is None


def test_the_summary_window_keeps_turns_without_input_without_inventing_text() -> None:
    state = w.game_state((w.TAVERN,), "Erste Zeile.", "Zweite Zeile.", inputs=(None, None))
    state = replace(state, story=replace(state.story, summaries=()))
    store = FakeStore(state, run_with())
    summary_port = FakeSummaryPort()
    turns, _ = workflow(
        summary_port=summary_port, store=store, summary_interval=3, player_input=None
    )

    result = turns.apply(turn_request())

    assert isinstance(result, Success), result
    assert result.data.summary_failure is None
    assert [turn.player_input for turn in summary_port.call.request.turns] == [None] * 3
    assert store.committed.turn.sequence == StorySequence(3)


def test_summarizing_a_turn_without_input_works_with_diagnostics() -> None:
    summarize = SummarizeStory(
        SummaryPromptSelectionResolver(FilePromptPackageCatalog(PROMPT_ROOT)),
        FixedConfigurationResolver(),
        FakeSummaryPort(),
        FakeDiagnosticsLog(),
    )

    result = summarize.apply(
        SummarizeStoryRequest((SummarizedTurn(None, "Odo wartet."),), w.configuration())
    )

    assert isinstance(result, Success), result
