"""Split a logged prompt into titled blocks for the web view.

System prompts are matched word for word against the texts of the prompt
package files; a text that differs (for example edited in the admin) stays
unassigned. User prompts carry ``[section]`` markers already. The segments of
a prompt always add up to the logged text.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

DEFAULT_PROMPTS = Path(__file__).resolve().parent.parent / "Backend" / "prompts"
UNASSIGNED = "nicht zugeordnet"
_MARKER = re.compile(r"^\[([a-z_]+(?: \d+)?)\]$", re.MULTILINE)

Blocks = list[tuple[str, str]]
Segments = list[dict[str, str]]


def _package_blocks(document: dict) -> Blocks:
    found = [(f"Aufgabe: {t['id']}", t["text"]) for t in document.get("tasks", [])]
    found += [(f"Direktive: {d['id']}", d["text"]) for d in document.get("directives", [])]
    found += [(f"Option: {c['id']} / {o['id']}", o["description"])
              for c in document.get("categories", []) for o in c.get("options", [])]
    return [(title, text.strip()) for title, text in found if text.strip()]


class PromptBlocks:
    """The ``(title, text)`` pairs of all package files, reread when one changed."""

    def __init__(self, root: Path = DEFAULT_PROMPTS) -> None:
        self._root = root
        self._stamp: list[tuple[str, int]] | None = None
        self._blocks: Blocks = []

    def load(self) -> Blocks:
        files = sorted(self._root.rglob("*.toml"))
        stamp = [(str(f), f.stat().st_mtime_ns) for f in files]
        if stamp != self._stamp:
            self._blocks = []
            for file in files:
                try:
                    self._blocks += _package_blocks(tomllib.loads(file.read_text(encoding="utf-8")))
                except (OSError, ValueError, KeyError, TypeError):
                    continue  # a broken file only means fewer titles
            self._stamp = stamp
        return self._blocks


def system_segments(text: str, blocks: Blocks) -> Segments:
    spans: list[tuple[int, int, str]] = []
    # longest first, so a block quoted inside a longer one does not split it;
    # the sort is stable, so of equal texts the first file names the block
    for title, block in sorted(blocks, key=lambda item: -len(item[1])):
        start = text.find(block)
        while start != -1:
            end = start + len(block)
            if all(end <= a or start >= b for a, b, _ in spans):
                spans.append((start, end, title))
            start = text.find(block, end)
    cuts: list[tuple[int, str]] = []
    position = 0
    for start, end, title in sorted(spans):
        if text[position:start].strip():
            cuts.append((position, UNASSIGNED))
        cuts.append((start, title))
        position = end
    if text[position:].strip() or not cuts:
        cuts.append((position, UNASSIGNED))
    return _cut(text, cuts)


def user_segments(text: str) -> Segments:
    cuts = [(m.start(), m.group(1)) for m in _MARKER.finditer(text)]
    if not cuts or text[: cuts[0][0]].strip():
        cuts.insert(0, (0, UNASSIGNED))
    return _cut(text, cuts)


def _cut(text: str, cuts: list[tuple[int, str]]) -> Segments:
    starts = [0, *(start for start, _ in cuts[1:]), len(text)]
    return [{"title": title, "text": text[a:b]} for (_, title), a, b in zip(cuts, starts, starts[1:])]


def segments_for(role: str, text: str, blocks: Blocks) -> Segments | None:
    if role == "system":
        return system_segments(text, blocks)
    return user_segments(text) if role == "user" else None


def mark_grid(grid: dict, blocks: Blocks) -> None:
    """Add ``segments`` to the prompt parts of a text grid."""

    for step in grid.get("steps", []):
        for role in ("system", "user"):
            part = step["parts"].get(role)
            if part:
                part["segments"] = segments_for(role, part["text"], blocks)
