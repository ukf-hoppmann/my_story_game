"""Rolling summaries over an OpenAI-compatible provider."""

from __future__ import annotations

from story_game.application.llm import (
    LLMGenerationCall,
    StorySummaryPort,
    StorySummaryRequest,
    StorySummaryText,
)

from . import summary_wire
from .task_adapter import OpenAiCompatibleTaskAdapter, WireFormat

STANDARD_FORMAT: WireFormat[StorySummaryRequest, StorySummaryText] = WireFormat(
    summary_wire.build_request,
    lambda _call, response, _router: summary_wire.parse_response(response),
)


class OpenAiCompatibleStorySummaryAdapter(
    OpenAiCompatibleTaskAdapter[StorySummaryRequest, StorySummaryText], StorySummaryPort
):
    task = "summary"
    standard_format = STANDARD_FORMAT
    invalid_answer = "hat keine gültige Zusammenfassung geliefert."

    def summarize(self, call: LLMGenerationCall[StorySummaryRequest]):
        return self._run(call)


__all__ = ["OpenAiCompatibleStorySummaryAdapter", "STANDARD_FORMAT"]
