"""Analysis line ``prompt_origin``: where one model prompt came from (TASK-076).

Carries the prompt package and its version, the IDs of the task prompt and of
the directives, and the length of each prompt section. The IDs are
developer/admin-authored; one that does not fit ``Ident`` appears as a hash.
No prompt text and no story text.
"""

from __future__ import annotations

from collections.abc import Iterable

from story_game.application.diagnostics import DiagnosticsLog, Ident, ident_or_hash
from story_game.domain import GameConfiguration


def trace_prompt_origin(
    diagnostics: DiagnosticsLog,
    *,
    task: str,
    configuration: GameConfiguration,
    prompt_ids: Iterable[str],
    directive_ids: Iterable[str],
    sections: dict[str, str],
    flags: dict[str, bool] | None = None,
) -> None:
    """Trace the origin of a prompt.

    ``sections`` maps a section name to its text (only the length is traced);
    ``flags`` are call options such as ``with_evidence``.
    """

    lengths = {f"{name}_chars": len(text) for name, text in sections.items()}
    diagnostics.trace(
        "prompt_origin",
        task=Ident(task),
        package_id=ident_or_hash(configuration.prompt_package_id),
        package_version=ident_or_hash(configuration.prompt_package_version),
        prompt_ids=tuple(ident_or_hash(item) for item in prompt_ids),
        directive_ids=tuple(ident_or_hash(item) for item in directive_ids),
        **lengths,
        **(flags or {}),
    )


__all__ = ["trace_prompt_origin"]
