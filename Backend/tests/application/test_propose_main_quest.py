"""„Neue Hauptquest starten“: the proposal (llm-integration §6d, story-turn rule 9)."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

import pytest

from story_game.application import Failure, Success
from story_game.application.game_state import (
    RunAccessDenied,
    RunConflict,
    RunTurnInProgress,
)
from story_game.application.initialization_models import (
    MAIN_QUEST_DESCRIPTION_MAX_LENGTH,
    MAIN_QUEST_STAGE_TEXT_MAX_LENGTH,
    MAIN_QUEST_TITLE_MAX_LENGTH,
    ProposedMainQuest,
    ProposedStage,
)
from story_game.application.llm import LLMError, LLMErrorKind
from story_game.application.main_quest.draft_main_quest import DraftMainQuest
from story_game.application.main_quest.errors import GoalError, GoalErrorKind
from story_game.application.main_quest.propose_main_quest import (
    ProposeMainQuest,
    ProposeMainQuestRequest,
)
from story_game.application.player_input import NewPlayerInput
from story_game.application.select_always_included import SelectAlwaysIncluded
from story_game.application.story_turn_context_models import SelectionBudget
from story_game.application.story_turn_errors import StoryTurnError
from story_game.domain import (
    GoalStatus,
    StateRevision,
    StoryInitialization,
    StorySequence,
    StorySummarySegment,
)
from tests.application.goal_store_double import STRANGER, GoalStore, quest
from tests.application.main_quest_double import (
    NEXT_QUEST,
    ScriptedPort,
    derive_operation,
)
from tests.application.player_input_double import InMemoryPlayerInputStore
from tests.application.test_play_story_turn import INITIATOR, RUN_ID
from tests.application.world_tracking_double import FixedWorldTrackingPolicy
from tests.ids import sid

UNAVAILABLE = Failure(LLMError(LLMErrorKind.UNAVAILABLE, "weg"))
ENDED = quest(GoalStatus.COMPLETED, ended_at=StorySequence(1))


def with_opening(store: GoalStore) -> GoalStore:
    story = replace(
        store.state.story,
        initialization=StoryInitialization(
            "Maren kommt in ein Wirtshaus.",
            "Es regnet.",
            datetime(2026, 1, 1, tzinfo=UTC),
        ),
    )
    store.state = replace(store.state, story=story)
    return store


def summarized(store: GoalStore, through: int) -> GoalStore:
    segment = StorySummarySegment(
        StorySequence(1), StorySequence(through), "Bisher geschah viel.", StateRevision(1)
    )
    story = replace(store.state.story, summaries=(segment,))
    store.state = replace(store.state, story=story)
    return store


def propose(
    store,
    port=None,
    *,
    tracking=True,
    pending=False,
    rejected=(),
    initiator=INITIATOR,
    base=None,
):
    inputs = InMemoryPlayerInputStore()
    if pending:
        inputs.create_pending(
            NewPlayerInput(
                sid("input"), RUN_ID, INITIATOR.issuer, INITIATOR.subject, "Los."
            )
        )
    return ProposeMainQuest(
        store,
        store,
        inputs,
        FixedWorldTrackingPolicy(tracking),
        SelectAlwaysIncluded(),
        DraftMainQuest(derive_operation(port or ScriptedPort(Success(NEXT_QUEST)))),
        SelectionBudget(),
    ).apply(
        ProposeMainQuestRequest(
            RUN_ID, initiator, base or store.state.revision, tuple(rejected)
        )
    )


def test_the_proposal_reads_the_story_and_stores_nothing() -> None:
    store = with_opening(GoalStore(ENDED, turns=4))
    port = ScriptedPort(Success(NEXT_QUEST))

    result = propose(store, port)

    assert result == Success(NEXT_QUEST)
    assert store.commits == 0
    (call,) = port.calls
    request = call.request
    assert request.initial_prompt == "Maren kommt in ein Wirtshaus."
    assert request.narration == "Zug 4."
    assert "Zug 3." in request.story_state and "Zug 2." in request.story_state
    assert "Zug 4." not in request.story_state
    assert request.player_characters == ("Maren", "Alma", "Jonas")
    assert request.ended_quests == ("Finde den Geheimgang (erledigt)",)


@pytest.mark.parametrize("through", [2, 4])
def test_summaries_and_turns_are_selected_as_in_a_turn(through: int) -> None:
    store = summarized(GoalStore(ENDED, turns=4), through)
    port = ScriptedPort(Success(NEXT_QUEST))

    propose(store, port)

    story_state = port.calls[0].request.story_state
    assert "Bisher geschah viel." in story_state
    # At least two turns stay verbatim before the latest one.
    assert "Zug 2." in story_state and "Zug 3." in story_state
    assert "Zug 1." not in story_state and "Zug 4." not in story_state


def test_without_a_turn_the_opening_is_the_latest_section() -> None:
    store = with_opening(GoalStore(turns=0))
    port = ScriptedPort(Success(NEXT_QUEST))

    propose(store, port)

    request = port.calls[0].request
    assert request.narration == "Es regnet."
    assert "Es regnet." not in request.story_state


def test_rejected_titles_count_like_ended_quests() -> None:
    port = ScriptedPort(Success(NEXT_QUEST))

    propose(GoalStore(ENDED), port, rejected=("Den Turm besteigen", "Fliehen"))

    assert port.calls[0].request.ended_quests == (
        "Finde den Geheimgang (erledigt)",
        "Den Turm besteigen (abgelehnt)",
        "Fliehen (abgelehnt)",
    )


def test_a_failed_call_is_tried_once_more() -> None:
    port = ScriptedPort(UNAVAILABLE, Success(NEXT_QUEST))

    assert propose(GoalStore(), port) == Success(NEXT_QUEST)
    assert len(port.calls) == 2


def test_two_failed_calls_fail_the_proposal() -> None:
    port = ScriptedPort(UNAVAILABLE)

    result = propose(GoalStore(), port)

    assert isinstance(result, Failure) and isinstance(result.error, StoryTurnError)
    assert len(port.calls) == 2


def test_a_text_over_the_limit_is_cut_at_a_word_and_ends_with_an_ellipsis() -> None:
    long = ProposedMainQuest(
        "Wort " * 40, "Satz " * 300, (ProposedStage("Teil " * 60, 2),)
    )

    result = propose(GoalStore(), ScriptedPort(Success(long)))

    assert isinstance(result, Success), result
    assert result.data.title == "Wort " * 23 + "Wort…"
    assert result.data.description.endswith("Satz…")
    assert len(result.data.title) <= MAIN_QUEST_TITLE_MAX_LENGTH
    assert len(result.data.description) <= MAIN_QUEST_DESCRIPTION_MAX_LENGTH
    (stage,) = result.data.stages
    assert stage.text.endswith("Teil…") and stage.target == 2
    assert len(stage.text) <= MAIN_QUEST_STAGE_TEXT_MAX_LENGTH


def _rejected(store, expected, **options) -> None:
    port = ScriptedPort(Success(NEXT_QUEST))

    result = propose(store, port, **options)

    assert isinstance(result, Failure), result
    if isinstance(expected, GoalErrorKind):
        assert isinstance(result.error, GoalError), result.error
        assert result.error.kind is expected
    else:
        assert isinstance(result.error, expected), result.error
    assert port.calls == []


def test_every_refusal_comes_before_the_model_call() -> None:
    _rejected(GoalStore(), RunAccessDenied, initiator=STRANGER)
    _rejected(GoalStore(), RunConflict, base=StateRevision(9))
    _rejected(GoalStore(quests_enabled=False), GoalErrorKind.QUESTS_DISABLED)
    _rejected(GoalStore(quest()), GoalErrorKind.MAIN_QUEST_ALREADY_OPEN)
    _rejected(GoalStore(), GoalErrorKind.WORLD_TRACKING_DISABLED, tracking=False)
    _rejected(GoalStore(), RunTurnInProgress, pending=True)
