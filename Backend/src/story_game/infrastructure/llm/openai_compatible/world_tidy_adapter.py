"""The tidying call over an OpenAI-compatible provider."""

from __future__ import annotations

from story_game.application.llm import (
    LLMGenerationCall,
    WorldTidyPort,
    WorldTidyRequest,
    WorldTidyVerdict,
)

from . import world_tidy_wire
from .task_adapter import OpenAiCompatibleTaskAdapter, WireFormat

FORMAT: WireFormat[WorldTidyRequest, WorldTidyVerdict] = WireFormat(
    world_tidy_wire.build_request,
    lambda _call, response, _router: world_tidy_wire.parse_response(response),
)


class OpenAiCompatibleWorldTidyAdapter(
    OpenAiCompatibleTaskAdapter[WorldTidyRequest, WorldTidyVerdict],
    WorldTidyPort,
):
    task = "world_tidy"
    standard_format = FORMAT
    invalid_answer = "hat keine gültige Antwort zum Aufräumen geliefert."

    def find(self, call: LLMGenerationCall[WorldTidyRequest]):
        return self._run(call)


__all__ = ["FORMAT", "OpenAiCompatibleWorldTidyAdapter"]
