"""Story generation over an OpenAI-compatible provider."""

from __future__ import annotations

from story_game.application.llm import (
    LLMGenerationCall,
    StoryGenerationPort,
    StoryGenerationRequest,
    StoryGenerationData,
)

from . import story_generation_wire
from .task_adapter import OpenAiCompatibleTaskAdapter, WireFormat

STANDARD_FORMAT: WireFormat[StoryGenerationRequest, StoryGenerationData] = WireFormat(
    story_generation_wire.build_request,
    lambda _call, response, _router: story_generation_wire.parse_response(response),
)


class OpenAiCompatibleStoryGenerationAdapter(
    OpenAiCompatibleTaskAdapter[StoryGenerationRequest, StoryGenerationData], StoryGenerationPort
):
    task = "story_generation"
    standard_format = STANDARD_FORMAT
    invalid_answer = "hat keine gültige Story-Prosa geliefert."

    def generate(self, call: LLMGenerationCall[StoryGenerationRequest]):
        return self._run(call)


__all__ = ["OpenAiCompatibleStoryGenerationAdapter", "STANDARD_FORMAT"]
