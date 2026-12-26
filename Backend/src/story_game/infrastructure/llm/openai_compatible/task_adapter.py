"""The one flow every task adapter of an OpenAI-compatible provider runs.

Check the provider, build the request, call the client, read the answer, log an
invalid answer and translate failures. What may differ between providers and
models, the wire format, is handed in as a value instead of copied code.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import ClassVar, Generic, Protocol, TypeVar

from story_game.application import Failure, Success
from story_game.application.llm import LLMError, LLMErrorKind, LLMGenerationCall
from story_game.utils.logging.router import LogRouter

from .error_mapping import to_llm_error
from .errors import TransportError
from .models import ChatRequest, ChatResponse
from .response_fingerprint import log_invalid_response

RequestT = TypeVar("RequestT")
DataT = TypeVar("DataT")


class ChatClient(Protocol):
    """The client surface the task adapters need."""

    def complete(self, request: ChatRequest) -> ChatResponse: ...


@dataclass(frozen=True, slots=True)
class WireFormat(Generic[RequestT, DataT]):
    """How one task's request is built and its answer is read.

    ``read_response`` raises ``ValueError`` (pydantic's ``ValidationError`` is
    one) for an answer the task cannot use.
    """

    build_request: Callable[[LLMGenerationCall[RequestT]], ChatRequest]
    read_response: Callable[[LLMGenerationCall[RequestT], ChatResponse, LogRouter], DataT]


class OpenAiCompatibleTaskAdapter(Generic[RequestT, DataT]):
    """Base of one adapter per task, bound to one provider per instance.

    A format given for the called model ID wins over the provider's
    ``wire_format``, which wins over the task's standard format.
    """

    task: ClassVar[str]
    """The field of ``TaskFormats`` that holds this task's format."""
    standard_format: ClassVar[WireFormat]
    invalid_answer: ClassVar[str]
    """Rest of the sentence "<provider> ..." for an unusable answer."""

    def __init__(
        self,
        client: ChatClient,
        provider_id: str,
        provider_label: str,
        router: LogRouter | None = None,
        *,
        wire_format: WireFormat[RequestT, DataT] | None = None,
        model_formats: Mapping[str, WireFormat[RequestT, DataT]] | None = None,
    ) -> None:
        self._client = client
        self._provider_id = provider_id
        self._provider_label = provider_label
        self._router = router if router is not None else LogRouter.silent()
        self._format = wire_format if wire_format is not None else self.standard_format
        self._model_formats = dict(model_formats or {})

    def _adapter_name(self) -> str:
        """The label as part of the compound "<name>-Adapter"."""

        return self._provider_label.replace(" ", "-")

    def _run(self, call: LLMGenerationCall[RequestT]) -> Success[DataT] | Failure[LLMError]:
        if call.model_selection.provider_id != self._provider_id:
            return Failure(
                LLMError(
                    LLMErrorKind.CONFIGURATION,
                    f"Der {self._adapter_name()}-Adapter wurde mit einem anderen Provider aufgerufen.",
                )
            )
        wire = self._model_formats.get(call.model_selection.model_id, self._format)
        try:
            request = wire.build_request(call)
            response = self._client.complete(request)
        except TransportError as error:
            return Failure(to_llm_error(error))
        try:
            return Success(wire.read_response(call, response, self._router))
        except ValueError as error:
            log_invalid_response(
                request, response.text, error, call_id=response.call_id, router=self._router
            )
            return Failure(
                LLMError(
                    LLMErrorKind.INVALID_RESPONSE,
                    f"{self._provider_label} {self.invalid_answer}",
                )
            )


__all__ = ["ChatClient", "OpenAiCompatibleTaskAdapter", "WireFormat"]
