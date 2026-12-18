"""Log-Kontext: IDs, die jede Logzeile eines Vorgangs tragen soll.

``bind(**ids)`` setzt IDs (z. B. ``request_id``, ``run_id``, ``input_id``) für
die Dauer eines ``with``-Blocks; ``current()`` liefert den aktuellen Stand.
Der Kontext liegt in einer ``ContextVar`` und ist damit je Thread und je
asynchronem Task getrennt. Verschachtelte ``bind``-Aufrufe ergänzen den
äußeren Kontext und stellen ihn beim Verlassen wieder her.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from types import MappingProxyType
from collections.abc import Mapping

_context: ContextVar[Mapping[str, object]] = ContextVar(
    "story_game_log_context", default=MappingProxyType({})
)


@contextmanager
def bind(**ids: object) -> Iterator[None]:
    """Ergänzt den Kontext um ``ids``; ``None``-Werte werden nicht gebunden."""

    merged = {**_context.get(), **{k: v for k, v in ids.items() if v is not None}}
    token = _context.set(MappingProxyType(merged))
    try:
        yield
    finally:
        _context.reset(token)


def current() -> dict[str, object]:
    """Kopie des aktuellen Kontexts."""

    return dict(_context.get())


__all__ = ["bind", "current"]
