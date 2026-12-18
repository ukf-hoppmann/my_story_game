"""Shared ``DiagnosticsLog`` test double for TASK-024 coverage.

Records every ``record()`` and ``trace()`` call verbatim so a test can assert
that an operation logs the right event at the right point, without asserting
anything about how the infrastructure adapter renders it.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from story_game.application.diagnostics import (
    ContentRef,
    LogEvent,
    new_content_ref,
    safe_fields,
)


@dataclass
class FakeDiagnosticsLog:
    recorded: list[LogEvent] = field(default_factory=list)
    traced: list[tuple[str, dict[str, object]]] = field(default_factory=list)
    contents: list[tuple[str, ContentRef, dict[str, object]]] = field(default_factory=list)

    def record(self, event: LogEvent) -> None:
        self.recorded.append(event)

    def trace(self, step: str, **fields: object) -> None:
        safe_fields(fields)  # a programming error must show up in every test
        self.traced.append((step, fields))

    def content(self, kind: str, **texts: object) -> ContentRef:
        ref = new_content_ref()
        self.contents.append((kind, ref, texts))
        return ref
