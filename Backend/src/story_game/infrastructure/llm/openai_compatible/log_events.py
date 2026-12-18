"""Typisierte Betriebs-Events des OpenAI-kompatiblen Clients und seiner Adapter.

Namen und Felder bleiben, wie ``tools/llm_log_report`` sie liest. Keines dieser
Events trägt Spieler- oder Modelltext: nur Größen, Zähler, Codes und die
Fehlerzeile des Providers.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from story_game.application.diagnostics import EventLevel, LogEvent
from story_game.utils.logging.router import LogChannel, LogLevel, LogRouter

_LEVELS = {
    EventLevel.INFO: LogLevel.INFO,
    EventLevel.WARNING: LogLevel.WARNING,
    EventLevel.ERROR: LogLevel.ERROR,
}


def emit_operational(router: LogRouter, event: LogEvent) -> None:
    router.emit(
        LogChannel.OPERATIONAL,
        event.log_name(),
        _LEVELS[event.log_level()],
        **event.log_fields(),
    )


@dataclass(frozen=True, slots=True)
class LlmCall:
    """Eine Zusammenfassungszeile je Modellaufruf (``llm.call``)."""

    call_id: str
    call_type: str
    model: str
    duration_ms: int
    error_kind: str | None
    http_status: int | None
    provider_error: str | None = None
    metrics: Mapping[str, object] = field(default_factory=dict)

    def log_name(self) -> str:
        return "llm.call"

    def log_level(self) -> EventLevel:
        return EventLevel.INFO if self.error_kind is None else EventLevel.WARNING

    def log_fields(self) -> Mapping[str, object]:
        fields: dict[str, object] = {
            "call_id": self.call_id,
            "call_type": self.call_type,
            "model": self.model,
            "duration_ms": self.duration_ms,
            "result": "ok" if self.error_kind is None else "error",
            "error_kind": self.error_kind,
            "http_status": self.http_status,
        }
        if self.provider_error is not None:
            fields["provider_error"] = self.provider_error
        fields.update(self.metrics)
        return fields


@dataclass(frozen=True, slots=True)
class LlmResponseInvalid:
    """Form einer Antwort, die der Adapter verworfen hat (``llm.response_invalid``)."""

    fields: Mapping[str, object]

    def log_name(self) -> str:
        return "llm.response_invalid"

    def log_level(self) -> EventLevel:
        return EventLevel.WARNING

    def log_fields(self) -> Mapping[str, object]:
        return self.fields


@dataclass(frozen=True, slots=True)
class LinkQuantityDropped:
    """Eine Menge an einer Nicht-Besitz-Beziehung wurde verworfen."""

    kind: str
    call_id: str | None
    source_ref_shape: str
    target_ref_shape: str
    quantity: int

    def log_name(self) -> str:
        return "openai_compatible.link_quantity_dropped"

    def log_level(self) -> EventLevel:
        return EventLevel.WARNING

    def log_fields(self) -> Mapping[str, object]:
        return {
            "kind": self.kind,
            "call_id": self.call_id,
            "source_ref_shape": self.source_ref_shape,
            "target_ref_shape": self.target_ref_shape,
            "quantity": self.quantity,
        }


__all__ = ["LinkQuantityDropped", "LlmCall", "LlmResponseInvalid", "emit_operational"]
