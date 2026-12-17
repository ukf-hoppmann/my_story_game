from __future__ import annotations

import pytest

from story_game.application.llm import LLMError, LLMErrorKind
from story_game.application.llm.contracts import LLMError as ContractLLMError
from story_game.application.story_turn_errors import (
    StoryTurnErrorKind,
    story_model_failure,
)


def test_a_model_timeout_becomes_its_own_kind_with_the_configured_limit() -> None:
    cause = LLMError(LLMErrorKind.TIMEOUT, "Zeitüberschreitung.", True, 600.0)

    error = story_model_failure(cause)

    assert error.kind is StoryTurnErrorKind.MODEL_TIMEOUT
    assert error.kind.value == "model_timeout"
    assert error.cause is cause
    assert error.cause.timeout_seconds == 600.0


def test_a_timeout_without_known_limit_stays_a_timeout() -> None:
    error = story_model_failure(LLMError(LLMErrorKind.TIMEOUT, "Zeitüberschreitung."))

    assert error.kind is StoryTurnErrorKind.MODEL_TIMEOUT
    assert error.cause is not None and error.cause.timeout_seconds is None


@pytest.mark.parametrize(
    ("llm_kind", "expected"),
    [
        (LLMErrorKind.UNAVAILABLE, StoryTurnErrorKind.MODEL_FAILURE),
        (LLMErrorKind.RATE_LIMITED, StoryTurnErrorKind.MODEL_FAILURE),
        (LLMErrorKind.INVALID_RESPONSE, StoryTurnErrorKind.INVALID_MODEL_RESPONSE),
    ],
)
def test_other_model_failures_keep_their_kinds(llm_kind, expected) -> None:
    assert story_model_failure(LLMError(llm_kind, "Fehler.")).kind is expected


def test_the_limit_must_be_positive() -> None:
    with pytest.raises(ValueError):
        ContractLLMError(LLMErrorKind.TIMEOUT, "Zeit.", timeout_seconds=0)
