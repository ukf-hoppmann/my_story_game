"""Modellaufruf über den OpenAI-kompatiblen Client des Backends, mit Messung.

Der Adapter des Backends liefert nur den geprüften Vorschlag. Das Tool braucht
zusätzlich Token, Denken, ``finish_reason`` und Dauer; deshalb ruft es den
Client direkt auf und liest die Antwort über einen Hook des HTTP-Clients mit.
Anfrage (``build_request``) und Auswertung (``parse_response``) sind die des
Spiels.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx
from pydantic import ValidationError as PydanticError

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.llm import (
    GenerationConfiguration,
    GenerationConfigurationResolver,
    GenerationOptions,
    GenerationTask,
    LLMError,
    LLMErrorKind,
    LLMGenerationCall,
    TurnChangeCandidate,
    TurnExtractionPort,
    TurnExtractionRequest,
)
from story_game.infrastructure.configuration.llm import TomlLlmConfigurationLoader
from story_game.infrastructure.llm.gemini.settings import gemini_settings
from story_game.infrastructure.llm.groq.settings import groq_settings
from story_game.infrastructure.llm.lmstudio.settings import lmstudio_settings
from story_game.infrastructure.llm.openai_compatible import (
    ChatRequest,
    ChatResponse,
    OpenAiCompatibleClient,
    OpenAiCompatibleSettings,
    TransportError,
    to_llm_error,
)
from story_game.infrastructure.llm.openai_compatible import turn_extraction_wire
from story_game.infrastructure.llm.openai_compatible.reasoning_shape import measure_reasoning
from story_game.utils.logging.router import LogRouter


REASONING_LEVELS = ("none", "low", "medium", "high")
"""Werte für ``reasoning_effort`` (OpenAI-kompatibel; LM Studio, Groq, Gemini)."""


@dataclass(frozen=True, slots=True)
class ReasoningChoice:
    """Denk-Einstellung nur für die Messung: allgemein und je V3-Schritt.

    ``None`` heißt: kein ``reasoning_effort`` senden, also wie im Spiel.
    """

    default: str | None = None
    events: str | None = None
    extraction: str | None = None

    def for_step(self, step: str) -> str | None:
        specific = {"events": self.events, "extraction": self.extraction}.get(step)
        return specific or self.default

    def label(self, *, two_step: bool) -> str | None:
        """Kurzname für Messschlüssel und Bericht; ``None`` ohne Einstellung."""

        extraction = self.for_step("extraction")
        if not two_step:
            return extraction
        events = self.for_step("events")
        if events is None and extraction is None:
            return None
        if events == extraction:
            return events
        return f"{events or 'an'}/{extraction or 'an'}"


class ReasoningClient(httpx.Client):
    """HTTP-Client, der bei gesetztem ``effort`` ``reasoning_effort`` in JSON-Anfragen einfügt.

    So bleibt der Modell-Client des Spiels unverändert; nur die Messung schaltet.
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._local = threading.local()

    @property
    def effort(self) -> str | None:
        """Je Thread, weil V4 mehrere Aufrufe gleichzeitig schickt."""

        return getattr(self._local, "effort", None)

    @effort.setter
    def effort(self, value: str | None) -> None:
        self._local.effort = value

    def build_request(self, method: str, url: Any, **kwargs: Any) -> httpx.Request:
        body = kwargs.get("json")
        if self.effort is not None and isinstance(body, dict):
            kwargs["json"] = {**body, "reasoning_effort": self.effort}
        return super().build_request(method, url, **kwargs)


@dataclass(slots=True)
class CallRecord:
    """Zahlen eines Modellaufrufs (textfrei) und seine Texte (nur für die Inhaltsdatei)."""

    step: str
    duration_s: float
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    reasoning_tokens: int | None = None
    finish_reason: str | None = None
    error_kind: str | None = None
    http_status: int | None = None
    reasoning: dict[str, Any] | None = None
    reasoning_effort: str | None = None
    # Nur Inhaltsdatei:
    prompt: dict[str, Any] = field(default_factory=dict)
    answer: str | None = None
    reasoning_text: str | None = None
    error_message: str | None = None

    def numbers(self) -> dict[str, Any]:
        return {
            "step": self.step,
            "duration_s": round(self.duration_s, 2),
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "reasoning_tokens": self.reasoning_tokens,
            "finish_reason": self.finish_reason,
            "error_kind": self.error_kind,
            "http_status": self.http_status,
            "reasoning": self.reasoning,
            "reasoning_effort": self.reasoning_effort,
        }

    def texts(self) -> dict[str, Any]:
        return {
            "step": self.step,
            "prompt": self.prompt,
            "answer": self.answer,
            "reasoning": self.reasoning_text,
            "error_message": self.error_message,
        }


class ResponseRecorder(threading.local):
    """Merkt sich je Thread die letzte rohe Antwort (JSON) des HTTP-Clients."""

    def __init__(self) -> None:
        self.document: Any = None
        self.status: int | None = None

    def reset(self) -> None:
        self.document, self.status = None, None

    def hook(self, response: httpx.Response) -> None:
        response.read()
        self.status = response.status_code
        try:
            self.document = response.json()
        except ValueError:
            self.document = None


def _message(document: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    choices = document.get("choices") if isinstance(document, dict) else None
    choice = choices[0] if isinstance(choices, list) and choices and isinstance(choices[0], dict) else {}
    message = choice.get("message")
    return choice, message if isinstance(message, dict) else {}


def _int(value: object) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


class ModelRunner:
    """Führt ChatRequests aus und sammelt je Aufruf einen ``CallRecord``."""

    def __init__(
        self,
        clients: dict[str, OpenAiCompatibleClient],
        recorder: ResponseRecorder,
        *,
        reasoning: ReasoningChoice | None = None,
        http: ReasoningClient | None = None,
    ) -> None:
        self._clients = clients
        self._recorder = recorder
        self._reasoning = reasoning or ReasoningChoice()
        self._http = http
        self.records: list[CallRecord] = []

    def use(self, reasoning: ReasoningChoice | None) -> None:
        """Denk-Einstellung für die folgenden Aufrufe (``None``: wie im Spiel)."""

        self._reasoning = reasoning or ReasoningChoice()

    def take(self) -> list[CallRecord]:
        taken, self.records = self.records, []
        return taken

    def complete(
        self, request: ChatRequest, provider_id: str, step: str, prompt: dict[str, Any]
    ) -> tuple[ChatResponse | None, TransportError | None, CallRecord]:
        record = CallRecord(step, 0.0, prompt=prompt)
        record.reasoning_effort = self._reasoning.for_step(step)
        self.records.append(record)
        client = self._clients.get(provider_id)
        if client is None:
            record.error_kind = "configuration"
            record.error_message = f"Unbekannter Provider {provider_id!r}"
            return None, None, record
        self._recorder.reset()
        started = time.perf_counter()
        response: ChatResponse | None = None
        failure: TransportError | None = None
        if self._http is not None:
            self._http.effort = record.reasoning_effort
        try:
            response = client.complete(request)
        except TransportError as error:
            failure = error
            record.error_kind = error.kind.value
            record.error_message = error.message
        finally:
            if self._http is not None:
                self._http.effort = None
        record.duration_s = time.perf_counter() - started
        self._fill_from_document(record, request)
        if response is not None:
            record.answer = response.text
        return response, failure, record

    def _fill_from_document(self, record: CallRecord, request: ChatRequest) -> None:
        record.http_status = self._recorder.status
        choice, message = _message(self._recorder.document)
        document = self._recorder.document if isinstance(self._recorder.document, dict) else {}
        usage = document.get("usage") if isinstance(document.get("usage"), dict) else {}
        details = usage.get("completion_tokens_details")
        details = details if isinstance(details, dict) else {}
        record.prompt_tokens = _int(usage.get("prompt_tokens"))
        record.completion_tokens = _int(usage.get("completion_tokens"))
        record.reasoning_tokens = _int(details.get("reasoning_tokens"))
        finish = choice.get("finish_reason")
        record.finish_reason = finish if isinstance(finish, str) else None
        if record.answer is None and isinstance(message.get("content"), str):
            record.answer = message["content"]
        for key in ("reasoning_content", "reasoning"):
            value = message.get(key)
            if isinstance(value, str) and value.strip():
                schema = None if request.response_format is None else request.response_format.schema
                record.reasoning_text = value
                record.reasoning = measure_reasoning(value, schema)
                break


class MeasuringExtractionPort(TurnExtractionPort):
    """Der Extraktions-Port des Spiels, aber mit Messung und ohne Provider-Weiche."""

    def __init__(self, runner: ModelRunner, step: str = "extraction") -> None:
        self._runner = runner
        self._step = step

    def extract(
        self, call: LLMGenerationCall[TurnExtractionRequest]
    ) -> OperationResult[TurnChangeCandidate, LLMError]:
        request = turn_extraction_wire.build_request(call)
        prompt = {
            "system_prompts": list(call.request.system_prompts),
            "world_state": call.request.world_state,
            "narration": call.request.narration,
            "language": call.request.language,
            "with_evidence": call.request.with_evidence,
        }
        response, failure, record = self._runner.complete(
            request, call.model_selection.provider_id, self._step, prompt
        )
        if response is None:
            if failure is None:
                return Failure(LLMError(LLMErrorKind.CONFIGURATION, record.error_message or ""))
            return Failure(to_llm_error(failure))
        try:
            return Success(
                turn_extraction_wire.parse_response(
                    call, response.text, call_id=response.call_id, router=LogRouter.silent()
                )
            )
        except (PydanticError, ValueError) as error:
            record.error_kind = "invalid_response"
            record.error_message = str(error)[:2000]
            return Failure(
                LLMError(
                    LLMErrorKind.INVALID_RESPONSE,
                    "Das Modell hat keinen gültigen Änderungsvorschlag geliefert.",
                )
            )


class LimitedResolver(GenerationConfigurationResolver):
    """Überschreibt das Token-Limit der Aufgabe; sonst bleibt alles wie im Spiel."""

    def __init__(self, inner: GenerationConfigurationResolver, max_tokens: int | None) -> None:
        self._inner = inner
        self._max_tokens = max_tokens

    def resolve(
        self, task: GenerationTask
    ) -> OperationResult[GenerationConfiguration, LLMError]:
        resolved = self._inner.resolve(task)
        if isinstance(resolved, Failure) or self._max_tokens is None:
            return resolved
        options = GenerationOptions(
            resolved.data.generation_options.temperature, self._max_tokens
        )
        return Success(GenerationConfiguration(resolved.data.model_selection, options))


def build_runner(
    llm_config: Path,
    *,
    lmstudio_url: str | None = None,
    timeout_seconds: float | None = None,
    reasoning: ReasoningChoice | None = None,
) -> tuple[ModelRunner, ResponseRecorder]:
    """Clients für alle Provider aus ``llm.toml`` (wie die Komposition des Spiels).

    ``timeout_seconds`` ersetzt nur für die Messung die Wartezeit aus ``llm.toml``.
    """

    recorder = ResponseRecorder()
    http_client = ReasoningClient(event_hooks={"response": [recorder.hook]})

    def configuration() -> Any:
        return TomlLlmConfigurationLoader().load(llm_config)

    def lmstudio() -> OpenAiCompatibleSettings:
        provider = configuration().provider("lmstudio")
        return lmstudio_settings(
            lmstudio_url or provider.base_url, timeout_seconds=timeout_seconds or provider.timeout_seconds
        )

    def groq() -> OpenAiCompatibleSettings:
        provider = configuration().provider("groq")
        return groq_settings(
            provider.base_url, api_token=provider.api_key, timeout_seconds=timeout_seconds or provider.timeout_seconds
        )

    def gemini() -> OpenAiCompatibleSettings:
        provider = configuration().provider("gemini")
        return gemini_settings(
            provider.base_url, api_token=provider.api_key, timeout_seconds=timeout_seconds or provider.timeout_seconds
        )

    clients = {
        name: OpenAiCompatibleClient(factory, http_client=http_client)
        for name, factory in (("lmstudio", lmstudio), ("groq", groq), ("gemini", gemini))
    }
    return ModelRunner(clients, recorder, reasoning=reasoning, http=http_client), recorder
