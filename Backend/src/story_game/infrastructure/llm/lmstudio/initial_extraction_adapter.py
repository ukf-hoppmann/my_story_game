"""LM Studio structured-output adapter for initial WorldState extraction."""

from __future__ import annotations

from typing import Protocol

from pydantic import ValidationError as PydanticError

from story_game.application import Failure, Success
from story_game.application.llm import (
    InitialWorldExtractionPort,
    InitialWorldExtractionRequest,
    LLMError,
    LLMErrorKind,
    LLMGenerationCall,
)

from ..openai_compatible import ChatRequest, ChatResponse, TransportError, to_llm_error
from story_game.utils.logging.router import LogRouter

from ..openai_compatible.response_fingerprint import log_invalid_response
from ..openai_compatible.initial_extraction_wire import build_request, parse_response


class LmStudioExtractionClient(Protocol):
    def complete(self, request: ChatRequest) -> ChatResponse: ...


class LmStudioInitialWorldExtractionAdapter(InitialWorldExtractionPort):
    """Request strict JSON and return only validated application candidates."""

    def __init__(self, client: LmStudioExtractionClient, router: LogRouter | None = None) -> None:
        self._client = client
        self._router = router if router is not None else LogRouter.silent()

    def extract(self, call: LLMGenerationCall[InitialWorldExtractionRequest]):
        if call.model_selection.provider_id != "lmstudio":
            return Failure(
                LLMError(
                    LLMErrorKind.CONFIGURATION,
                    "Der LM-Studio-Adapter wurde mit einem anderen Provider aufgerufen.",
                )
            )
        try:
            request = build_request(call)
            response = self._client.complete(request)
        except TransportError as error:
            return Failure(to_llm_error(error))

        try:
            return Success(parse_response(
                    response.text, call_id=response.call_id, router=self._router
                ))
        except (PydanticError, ValueError) as error:
            log_invalid_response(
                request, response.text, error, call_id=response.call_id, router=self._router
            )
            return Failure(
                LLMError(
                    LLMErrorKind.INVALID_RESPONSE,
                    "LM Studio hat keinen gültigen Initial-WorldState-Candidate geliefert.",
                )
            )
