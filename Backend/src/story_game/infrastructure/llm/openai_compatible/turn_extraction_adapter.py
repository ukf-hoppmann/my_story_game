"""One turn's change proposal over an OpenAI-compatible provider."""

from __future__ import annotations

from story_game.application.llm import (
    LLMGenerationCall,
    TurnExtractionPort,
    TurnExtractionRequest,
    TurnChangeCandidate,
)

from . import turn_extraction_wire
from .task_adapter import OpenAiCompatibleTaskAdapter, WireFormat

STANDARD_FORMAT: WireFormat[TurnExtractionRequest, TurnChangeCandidate] = WireFormat(
    turn_extraction_wire.build_request,
    lambda call, response, router: turn_extraction_wire.parse_response(
        call, response.text, call_id=response.call_id, router=router
    ),
)


class OpenAiCompatibleTurnExtractionAdapter(
    OpenAiCompatibleTaskAdapter[TurnExtractionRequest, TurnChangeCandidate], TurnExtractionPort
):
    task = "turn_extraction"
    standard_format = STANDARD_FORMAT
    invalid_answer = "hat keinen gültigen Änderungsvorschlag geliefert."

    def extract(self, call: LLMGenerationCall[TurnExtractionRequest]):
        return self._run(call)


__all__ = ["OpenAiCompatibleTurnExtractionAdapter", "STANDARD_FORMAT"]
