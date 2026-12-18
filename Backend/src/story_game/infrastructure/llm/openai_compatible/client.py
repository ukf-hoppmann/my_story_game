"""HTTP client shared by every OpenAI-compatible chat completions provider.

One provider (LM Studio, Groq, Gemini, ...) differs from another only in its
connection settings (base_url, whether an api_token is required, timeout) —
never in how the wire request/response is built or parsed. Provider packages
own their own ``*Settings`` factory (validating provider-specific invariants
such as "Groq requires an api_token") and construct this one client with it.
"""

from __future__ import annotations

import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlparse

import httpx

from story_game.application.diagnostics import Ident
from story_game.infrastructure.diagnostics import RouterDiagnosticsLog
from story_game.utils.logging.router import LogRouter

from .errors import TransportError, TransportErrorKind
from .log_events import LlmCall, emit_operational
from .models import ChatRequest, ChatResponse
from .reasoning_shape import trace_reasoning_shape
from .request_shape import trace_request_shape, trace_response_shape

_PROVIDER_ERROR_LIMIT = 500


@dataclass(frozen=True, slots=True)
class OpenAiCompatibleSettings:
    """Runtime-only connection settings for one OpenAI-compatible provider.

    Deliberately does not enforce "api_token is required" itself: LM Studio
    genuinely allows an unset token, while Groq/Gemini do not. That
    provider-specific invariant belongs in each provider's own settings
    factory, not in this shared, generic type.
    """

    base_url: str
    api_token: str | None = field(default=None, repr=False)
    timeout_seconds: float = 60.0

    def __post_init__(self) -> None:
        base_url = self.base_url.strip().rstrip("/")
        parsed = urlparse(base_url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("Die Provider-Base-URL muss eine HTTP- oder HTTPS-URL sein")
        if self.timeout_seconds <= 0:
            raise ValueError("Der Provider-Timeout muss positiv sein")
        object.__setattr__(self, "base_url", base_url)
        if self.api_token is not None:
            token = self.api_token.strip()
            object.__setattr__(self, "api_token", token or None)


class OpenAiCompatibleClient:
    """Perform transport and wire parsing without exposing HTTP to the application."""

    def __init__(
        self,
        settings: OpenAiCompatibleSettings | Callable[[], OpenAiCompatibleSettings],
        *,
        http_client: httpx.Client | None = None,
        router: LogRouter | None = None,
    ) -> None:
        self._resolve_settings = settings if callable(settings) else (lambda: settings)
        self._owns_client = http_client is None
        if http_client is not None:
            self._http_client = http_client
        else:
            # Deliberately does NOT resolve settings here: a provider whose
            # settings factory requires a not-yet-configured api_token (Groq,
            # Gemini) must not fail Composition Root startup just because it
            # was constructed, only when it is actually called. `complete()`
            # re-resolves and applies the real base_url/timeout/token before
            # every request.
            self._http_client = httpx.Client()
        self._router = router if router is not None else LogRouter.silent()
        self._diagnostics = RouterDiagnosticsLog(self._router)

    def close(self) -> None:
        """Close the internally owned HTTP client."""

        if self._owns_client:
            self._http_client.close()

    def complete(self, request: ChatRequest) -> ChatResponse:
        # Eine ID je Modellaufruf: verbindet llm.call, llm.response_invalid und
        # die Debug-Zeilen dieses Aufrufs.
        call_id = uuid.uuid4().hex
        try:
            settings = self._resolve_settings()
        except ValueError as error:
            # A provider-specific settings factory raises ValueError for a
            # missing/empty required api_token (e.g. no configs/llm.secrets.toml
            # entry yet). Translate it into the same typed family every other
            # transport failure uses instead of letting a raw ValueError cross
            # the port.
            raise TransportError(TransportErrorKind.AUTHENTICATION, str(error)) from error

        # Re-applying the current connection settings before every request lets
        # provider config (base_url/timeout) be reloaded from disk on each call,
        # matching how task/model selection is already reloaded per invocation.
        self._http_client.base_url = httpx.URL(f"{settings.base_url}/")
        self._http_client.timeout = httpx.Timeout(settings.timeout_seconds)

        payload: dict[str, Any] = {
            "model": request.model,
            "messages": [
                {"role": message.role, "content": message.content}
                for message in request.messages
            ],
            "stream": False,
        }
        if request.temperature is not None:
            payload["temperature"] = request.temperature
        if request.max_tokens is not None:
            payload["max_tokens"] = request.max_tokens
        if request.response_format is not None:
            response_format = request.response_format
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": response_format.name,
                    "strict": response_format.strict,
                    "schema": response_format.schema,
                },
            }

        headers = {"Content-Type": "application/json"}
        if settings.api_token:
            headers["Authorization"] = f"Bearer {settings.api_token}"

        # Der Roh-Request geht nur in den Inhaltskanal; die Analyse bekommt
        # nur den Verweis darauf.
        request_ref = self._diagnostics.content(
            "openai_compatible.request", call_id=call_id, payload=payload
        )
        self._diagnostics.trace(
            "openai_compatible.request",
            call_id=Ident(call_id),
            content=request_ref,
            message_count=len(request.messages),
        )

        trace_request_shape(self._router, request, call_id=call_id)
        call_type = (
            request.response_format.name if request.response_format is not None else "unstructured"
        )
        started = time.perf_counter()

        def log_call(
            error: TransportError | None,
            *,
            http_status: int | None,
            provider_error: str | None = None,
            **metrics: Any,
        ) -> None:
            # One summary line per call. Never carries prompt, story or model
            # text: only sizes, counters and the provider's own error text.
            emit_operational(
                self._router,
                LlmCall(
                    call_id=call_id,
                    call_type=call_type,
                    model=request.model,
                    duration_ms=round((time.perf_counter() - started) * 1000),
                    error_kind=None if error is None else error.kind.value,
                    http_status=http_status,
                    provider_error=provider_error,
                    metrics=metrics,
                ),
            )

        try:
            response = self._http_client.post("chat/completions", json=payload, headers=headers)
        except httpx.TimeoutException as error:
            self._diagnostics.trace(
                "openai_compatible.transport_error",
                call_id=Ident(call_id),
                kind=Ident("timeout"),
            )
            failure = TransportError(
                TransportErrorKind.TIMEOUT,
                "Die Verbindung zum Provider hat das Zeitlimit überschritten.",
                retryable=True,
                timeout_seconds=settings.timeout_seconds,
            )
            log_call(failure, http_status=None)
            raise failure from error
        except httpx.HTTPError as error:
            self._diagnostics.trace(
                "openai_compatible.transport_error",
                call_id=Ident(call_id),
                kind=Ident("unavailable"),
            )
            failure = TransportError(
                TransportErrorKind.UNAVAILABLE,
                "Der Provider ist nicht erreichbar.",
                retryable=True,
            )
            log_call(failure, http_status=None)
            raise failure from error

        response_ref = self._diagnostics.content(
            "openai_compatible.raw_response",
            call_id=call_id,
            status_code=response.status_code,
            body=response.text,
        )
        self._diagnostics.trace(
            "openai_compatible.raw_response",
            call_id=Ident(call_id),
            content=response_ref,
            status_code=response.status_code,
            body_chars=len(response.text),
        )

        if response.status_code >= 400:
            failure = _error_for_status(response.status_code, response.text, settings.timeout_seconds)
            log_call(
                failure,
                http_status=response.status_code,
                provider_error=response.text.strip()[:_PROVIDER_ERROR_LIMIT],
            )
            raise failure

        try:
            document = response.json()
        except ValueError as error:
            failure = TransportError(
                TransportErrorKind.INVALID_RESPONSE,
                "Der Provider hat kein gültiges JSON geliefert.",
            )
            log_call(failure, http_status=response.status_code)
            raise failure from error

        metrics = _response_metrics(document)
        # Before parsing: a call cut off at the limit still shows how it thought.
        trace_reasoning_shape(self._router, request, document, call_id=call_id)
        try:
            parsed = _parse_response(document, call_id)
        except TransportError as failure:
            log_call(failure, http_status=response.status_code, **metrics)
            raise
        log_call(None, http_status=response.status_code, **metrics)
        trace_response_shape(self._router, request, parsed.text, call_id=call_id)
        return parsed


def _error_for_status(
    status_code: int, response_text: str, timeout_seconds: float
) -> TransportError:
    del response_text
    if status_code in {401, 403}:
        return TransportError(
            TransportErrorKind.AUTHENTICATION,
            "Der Provider hat die Anfrage nicht authentifiziert.",
        )
    if status_code == 404:
        return TransportError(
            TransportErrorKind.MODEL_UNAVAILABLE,
            "Das konfigurierte Modell oder der Endpoint ist nicht verfügbar.",
        )
    if status_code == 429:
        return TransportError(
            TransportErrorKind.RATE_LIMITED,
            "Der Provider hat die Anfrage wegen einer Begrenzung abgelehnt.",
            retryable=True,
        )
    if status_code in {408, 504}:
        return TransportError(
            TransportErrorKind.TIMEOUT,
            "Der Provider hat die Anfrage nicht rechtzeitig verarbeitet.",
            retryable=True,
            timeout_seconds=timeout_seconds,
        )
    if status_code >= 500:
        return TransportError(
            TransportErrorKind.UNAVAILABLE,
            "Der Provider hat einen internen Serverfehler gemeldet.",
            retryable=True,
        )
    if status_code == 413:
        return TransportError(
            TransportErrorKind.CONTEXT_LIMIT,
            "Die Anfrage überschreitet das Kontextlimit.",
        )
    return TransportError(
        TransportErrorKind.INVALID_REQUEST,
        "Der Provider hat die Anfrage abgelehnt.",
    )


def _first_message(document: object) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Return the first choice and its message when the shape allows it."""

    if not isinstance(document, dict):
        return None, None
    choices = document.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        return None, None
    choice = choices[0]
    message = choice.get("message")
    return choice, message if isinstance(message, dict) else None


def _text_length(value: object) -> int | None:
    return len(value.strip()) if isinstance(value, str) else None


def _response_metrics(document: object) -> dict[str, Any]:
    """Sizes and counters of a response — never any of its text."""

    choice, message = _first_message(document)
    usage = document.get("usage") if isinstance(document, dict) else None
    usage = usage if isinstance(usage, dict) else {}
    details = usage.get("completion_tokens_details")
    details = details if isinstance(details, dict) else {}
    reasoning = None
    if message is not None:
        reasoning = _text_length(message.get("reasoning_content"))
        if reasoning is None:
            reasoning = _text_length(message.get("reasoning"))
    return {
        "finish_reason": None if choice is None else choice.get("finish_reason"),
        "prompt_tokens": usage.get("prompt_tokens"),
        "completion_tokens": usage.get("completion_tokens"),
        "total_tokens": usage.get("total_tokens"),
        "reasoning_tokens": details.get("reasoning_tokens"),
        "content_chars": None if message is None else _text_length(message.get("content")),
        "reasoning_chars": reasoning,
    }


def _parse_response(document: object, call_id: str) -> ChatResponse:
    if not isinstance(document, dict):
        raise TransportError(
            TransportErrorKind.INVALID_RESPONSE,
            "Die Provider-Antwort hat keine Objektstruktur.",
        )
    choice, message = _first_message(document)
    if choice is None:
        raise TransportError(
            TransportErrorKind.INVALID_RESPONSE,
            "Die Provider-Antwort enthält keine Auswahl.",
        )
    finish_reason = choice.get("finish_reason")
    # Checked before the emptiness test: a model cut off while still thinking
    # has no content, but the reason is the limit, not an empty answer.
    if finish_reason == "length":
        raise TransportError(
            TransportErrorKind.INCOMPLETE,
            "Der Provider hat die Antwort am Ausgabelimit abgeschnitten.",
        )
    if message is None or not isinstance(message.get("content"), str):
        raise TransportError(
            TransportErrorKind.INVALID_RESPONSE,
            "Die Provider-Antwort enthält keinen Textinhalt.",
        )
    text = message["content"].strip()
    if not text:
        raise TransportError(
            TransportErrorKind.INVALID_RESPONSE,
            "Der Provider hat eine leere Antwort geliefert.",
        )
    return ChatResponse(text=text, finish_reason=finish_reason, call_id=call_id)


__all__ = ["OpenAiCompatibleClient", "OpenAiCompatibleSettings"]
