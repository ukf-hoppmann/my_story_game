"""Typed failures of one regular story turn."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from story_game.application.llm.contracts import LLMError, LLMErrorKind


class StoryTurnErrorKind(StrEnum):
    INVALID_CONFIGURATION = "invalid_configuration"
    MODEL_FAILURE = "model_failure"
    MODEL_TIMEOUT = "model_timeout"
    INVALID_MODEL_RESPONSE = "invalid_model_response"
    INVALID_CANDIDATE_REFERENCE = "invalid_candidate_reference"
    DOMAIN_REJECTION = "domain_rejection"
    UNKNOWN_MEMBER = "unknown_member"
    RUN_NOT_ACTIVE = "run_not_active"
    TURN_IN_PROGRESS = "turn_in_progress"


@dataclass(frozen=True, slots=True)
class StoryTurnError:
    """Failure with its provider-independent model cause, if a model was called.

    Separate from ``StoryInitializationError`` on purpose: that type carries
    kinds like a missing player-character seed and stages named after
    initialization, which would describe a running turn wrongly.
    """

    kind: StoryTurnErrorKind
    message: str
    cause: LLMError | None = None

    def __post_init__(self) -> None:
        message = self.message.strip()
        if not message:
            raise ValueError("Zugfehler benötigen eine Meldung")
        object.__setattr__(self, "message", message)


def story_model_failure(cause: LLMError) -> StoryTurnError:
    """Keep unusable output and timeouts distinct from other model failures."""
    if cause.kind is LLMErrorKind.INVALID_RESPONSE:
        kind = StoryTurnErrorKind.INVALID_MODEL_RESPONSE
    elif cause.kind is LLMErrorKind.TIMEOUT:
        kind = StoryTurnErrorKind.MODEL_TIMEOUT
    else:
        kind = StoryTurnErrorKind.MODEL_FAILURE
    return StoryTurnError(kind, cause.message, cause)


__all__ = ["StoryTurnError", "StoryTurnErrorKind", "story_model_failure"]
