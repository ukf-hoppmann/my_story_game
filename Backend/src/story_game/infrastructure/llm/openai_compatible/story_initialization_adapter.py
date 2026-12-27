"""The opening of a story over an OpenAI-compatible provider."""

from __future__ import annotations

from story_game.application.llm import (
    LLMGenerationCall,
    StoryInitializationPort,
    StoryInitializationRequest,
    InitialStoryText,
)

from . import story_initialization_wire
from .task_adapter import OpenAiCompatibleTaskAdapter, WireFormat

STANDARD_FORMAT: WireFormat[StoryInitializationRequest, InitialStoryText] = WireFormat(
    story_initialization_wire.build_request,
    lambda call, response, _router: story_initialization_wire.parse_response(
        response, main_quest_wanted=call.request.main_quest_wanted
    ),
)


class OpenAiCompatibleStoryInitializationAdapter(
    OpenAiCompatibleTaskAdapter[StoryInitializationRequest, InitialStoryText], StoryInitializationPort
):
    task = "story_initialization"
    standard_format = STANDARD_FORMAT
    invalid_answer = "hat keine gültige Eröffnungsprosa geliefert."

    def generate(self, call: LLMGenerationCall[StoryInitializationRequest]):
        return self._run(call)


__all__ = ["OpenAiCompatibleStoryInitializationAdapter", "STANDARD_FORMAT"]
