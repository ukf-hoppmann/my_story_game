"""Ein einheitliches Dauerformat für den Log-Viewer (deutsch, mit Komma).

Unter 60 s „N s“ (unter 10 s mit einer Nachkommastelle, z. B. „5,0 s“), ab
60 s „M min SS s“. Die Seite (``content_log_web.html``, ``fmtDur``) rechnet
identisch; ein Test vergleicht beide.
"""

from __future__ import annotations

import math


def _round_half_up(value: float) -> int:
    return math.floor(value + 0.5)


def format_duration(seconds: float | None) -> str:
    if seconds is None:
        return "–"
    seconds = max(seconds, 0)
    tenths = _round_half_up(seconds * 10) / 10
    if tenths < 10:
        return f"{tenths:.1f}".replace(".", ",") + " s"
    whole = _round_half_up(seconds)
    if whole < 60:
        return f"{whole} s"
    return f"{whole // 60} min {whole % 60:02d} s"
