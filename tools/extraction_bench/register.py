"""Register und Ereignisliste für V3 (Schritt 1, ohne Backend-Änderung).

Das Register ist eine Zeile je Entität der vollen Projektion: Handle, Art,
Name, Aliase, ohne Beschreibung, Beziehungen und Tatsachen. Die Handles sind
die der vollen Projektion. Schritt 1 antwortet mit einem eigenen kleinen
Schema (``events``); Beleg-Zitate und Bezeichnungen sind Text und gehören nur
in die Inhaltsdatei.
"""

from __future__ import annotations

from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field

from story_game.application.story_prompt_sections import TurnExtractionProjection
from story_game.infrastructure.llm.json_schema import strict_json_schema
from story_game.infrastructure.llm.openai_compatible import ChatMessage, ChatRequest
from story_game.infrastructure.llm.openai_compatible.models import JsonSchema

EVENTS_SCHEMA_NAME = "turn_events"
ALIAS_SEPARATOR = " | "


class _WireEvent(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(min_length=1, description="Short label of the observable event.")
    handles: list[str] = Field(
        description="Handles from the register of the entries this event affects."
    )
    new: bool = Field(description="True if the event involves something not in the register.")
    evidence: str = Field(description="Verbatim quote from the narration that shows the event.")


class _WireEvents(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    events: list[_WireEvent]


@dataclass(frozen=True, slots=True)
class Event:
    title: str
    handles: tuple[str, ...]
    new: bool
    evidence: str


def build_register(projection: TurnExtractionProjection) -> str:
    """``e3 character Bertram | der Wirt; Wirt`` je Entität, in der Reihenfolge der Projektion."""

    lines = []
    for handle, shape in projection.entity_shapes.items():
        label, *aliases = shape.names
        line = f"{handle} {shape.kind.value} {label}"
        if aliases:
            line += ALIAS_SEPARATOR + "; ".join(aliases)
        lines.append(line)
    return "\n".join(lines)


def build_events_request(
    model_id: str,
    temperature: float | None,
    max_tokens: int | None,
    system_prompt: str,
    register: str,
    narration: str,
    language: str,
) -> ChatRequest:
    sections = (f"[language]\n{language}", f"[register]\n{register}", f"[narration]\n{narration}")
    return ChatRequest(
        model=model_id,
        messages=(
            ChatMessage("system", system_prompt),
            ChatMessage("user", "\n\n".join(sections)),
        ),
        temperature=temperature,
        max_tokens=max_tokens,
        response_format=JsonSchema(
            name=EVENTS_SCHEMA_NAME, strict=True, schema=strict_json_schema(_WireEvents)
        ),
    )


def parse_events(text: str) -> tuple[Event, ...]:
    """Wirft ``pydantic.ValidationError`` (ein ``ValueError``) bei ungültigem JSON oder Schema."""

    wire = _WireEvents.model_validate_json(text)
    return tuple(Event(e.title, tuple(e.handles), e.new, e.evidence) for e in wire.events)


def events_text(events: tuple[Event, ...]) -> str:
    """Abschnitt ``[events]`` für Schritt 2: je Ereignis eine Zeile."""

    lines = [
        f"{number}. {event.title} | Handles: {', '.join(event.handles) or '–'} | "
        f"neu: {'ja' if event.new else 'nein'}"
        for number, event in enumerate(events, 1)
    ]
    return "[events]\n" + ("\n".join(lines) if lines else "(keine Ereignisse)")
