from __future__ import annotations

from story_game.application import Failure, Success
from story_game.application.initialization_models import (
    MAIN_QUEST_TITLE_MAX_LENGTH,
    ProposedMainQuest,
    ProposedStage,
)
from story_game.application.llm import LLMError, LLMErrorKind
from story_game.application.main_quest.draft_main_quest import DraftMainQuest
from story_game.application.story_turn_errors import StoryTurnError
from tests.application.main_quest_double import (
    NEXT_QUEST,
    ScriptedPort,
    derive_operation,
)
from tests.application.test_derive_main_quest import request

UNAVAILABLE = Failure(LLMError(LLMErrorKind.UNAVAILABLE, "Nicht erreichbar."))


def draft(port) -> DraftMainQuest:
    return DraftMainQuest(derive_operation(port))


def test_a_successful_call_is_returned_after_one_attempt() -> None:
    port = ScriptedPort(Success(NEXT_QUEST))

    assert draft(port).apply(request()) == Success(NEXT_QUEST)
    assert len(port.calls) == 1


def test_a_failed_call_is_tried_once_more() -> None:
    port = ScriptedPort(UNAVAILABLE, Success(NEXT_QUEST))

    assert draft(port).apply(request()) == Success(NEXT_QUEST)
    assert len(port.calls) == 2


def test_two_failed_calls_return_the_failure() -> None:
    port = ScriptedPort(UNAVAILABLE)

    result = draft(port).apply(request())

    assert isinstance(result, Failure) and isinstance(result.error, StoryTurnError)
    assert len(port.calls) == 2


def test_long_texts_are_cut_at_a_word() -> None:
    long = ProposedMainQuest("Wort " * 40, "Satz " * 300, (ProposedStage("Teil " * 60, 2),))

    result = draft(ScriptedPort(Success(long))).apply(request())

    assert isinstance(result, Success)
    assert result.data.title == "Wort " * 23 + "Wort…"
    assert len(result.data.title) <= MAIN_QUEST_TITLE_MAX_LENGTH
    assert result.data.description.endswith("Satz…")
    (stage,) = result.data.stages
    assert stage.text.endswith("Teil…") and stage.target == 2
