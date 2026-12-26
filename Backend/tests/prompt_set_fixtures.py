"""A prompt root with two test sets; no set file is shipped any more."""

from __future__ import annotations

import atexit
import re
import tempfile
from pathlib import Path

SHIPPED = Path(__file__).parents[1] / "prompts" / "story.base" / "1.toml"
LABELS = ("chatgpt", "gemini")


def prompt_root_with_sets() -> Path:
    """The shipped default plus sets whose texts all carry their label."""
    directory = tempfile.TemporaryDirectory()
    atexit.register(directory.cleanup)
    root = Path(directory.name)
    package = root / "story.base"
    (package / "sets").mkdir(parents=True)
    text = SHIPPED.read_text(encoding="utf-8")
    (package / "1.toml").write_text(text, encoding="utf-8")
    for label in LABELS:
        marked = re.sub(
            r'^(text|description) = ("""\n|"(?!"))',
            lambda match: f"{match[1]} = {match[2]}[{label}] ",
            text,
            flags=re.MULTILINE,
        )
        (package / "sets" / f"{label}.toml").write_text(marked, encoding="utf-8")
    return root
