"""Adapter des Anwendungs-Ports ``DiagnosticsLog`` auf den ``LogRouter``.

``record`` geht in den Betriebskanal, ``trace`` in den Analysekanal und
``content`` in den Inhaltskanal. Welche Kanäle einen Schreiber haben, steht
im Router (Profil); dieser Adapter fragt nie nach dem Logmodus.
"""

from __future__ import annotations

from story_game.application.diagnostics import (
    ContentRef,
    EventLevel,
    LogEvent,
    new_content_ref,
    safe_fields,
)
from story_game.utils.logging.router import LogChannel, LogLevel, LogRouter

_LEVELS = {
    EventLevel.INFO: LogLevel.INFO,
    EventLevel.WARNING: LogLevel.WARNING,
    EventLevel.ERROR: LogLevel.ERROR,
}


class RouterDiagnosticsLog:
    def __init__(self, router: LogRouter) -> None:
        self._router = router

    def record(self, event: LogEvent) -> None:
        self._router.emit(
            LogChannel.OPERATIONAL,
            event.log_name(),
            _LEVELS[event.log_level()],
            **event.log_fields(),
        )

    def trace(self, step: str, **fields: object) -> None:
        # Die Prüfung läuft in jedem Profil, damit ein Programmierfehler nicht
        # erst im Modus ``debug`` auffällt.
        checked = safe_fields(fields)
        self._router.emit(LogChannel.ANALYSIS, step, LogLevel.DEBUG, **checked)

    def content(self, kind: str, **texts: object) -> ContentRef:
        ref = new_content_ref()
        self._router.emit(
            LogChannel.CONTENT, kind, LogLevel.DEBUG, content_id=ref.content_id, **texts
        )
        return ref


__all__ = ["RouterDiagnosticsLog"]
