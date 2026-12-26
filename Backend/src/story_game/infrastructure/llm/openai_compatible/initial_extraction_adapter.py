"""Initial WorldState extraction over an OpenAI-compatible provider."""

from __future__ import annotations

from story_game.application.llm import (
    LLMGenerationCall,
    InitialWorldExtractionPort,
    InitialWorldExtractionRequest,
    WorldInitializationCandidate,
)

from . import initial_extraction_wire
from .task_adapter import OpenAiCompatibleTaskAdapter, WireFormat

STANDARD_FORMAT: WireFormat[InitialWorldExtractionRequest, WorldInitializationCandidate] = WireFormat(
    initial_extraction_wire.build_request,
    lambda _call, response, router: initial_extraction_wire.parse_response(
        response.text, call_id=response.call_id, router=router
    ),
)


class OpenAiCompatibleInitialWorldExtractionAdapter(
    OpenAiCompatibleTaskAdapter[InitialWorldExtractionRequest, WorldInitializationCandidate], InitialWorldExtractionPort
):
    task = "initial_extraction"
    standard_format = STANDARD_FORMAT
    invalid_answer = "hat keinen gültigen Initial-WorldState-Candidate geliefert."

    def extract(self, call: LLMGenerationCall[InitialWorldExtractionRequest]):
        return self._run(call)


__all__ = ["OpenAiCompatibleInitialWorldExtractionAdapter", "STANDARD_FORMAT"]
