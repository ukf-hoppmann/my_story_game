"""File-backed catalog of the prompt sets of a package version.

A set is ``<root>/<package id>/sets/<label>.toml``. It has the structure of
its package version (tasks added later may be left out), and its ``package.version`` names that
version; the label is the file name.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

from story_game.application.llm import (
    InvalidPromptPackageError,
    PromptPackage,
    PromptPackageNotFoundError,
)
from story_game.application.prompt_sets import DEFAULT_PROMPT_SET, PromptSetReference, PromptSetSource

from .prompts import load_package_file

_LABEL = re.compile(r"^[a-z][a-z0-9_]{1,39}$")

# Tasks a set written before they existed may leave out: it overlays the
# default, so they come from there.
_OPTIONAL_TASKS = frozenset({"world_tidy"})


class FilePromptSetCatalog(PromptSetSource):
    def __init__(self, root: str | Path) -> None:
        self._root = Path(root)

    def references(self) -> tuple[PromptSetReference, ...]:
        """Every set file below the root, sorted; the version is the one the file declares."""
        if not self._root.is_dir():
            return ()
        return tuple(
            PromptSetReference(path.parent.parent.name, _declared_version(path), _label(path.stem))
            for path in sorted(self._root.glob("*/sets/*.toml"))
        )

    def load_set(self, package_id: str, package_version: str, label: str) -> PromptPackage:
        path = self._root / package_id / "sets" / f"{_label(label)}.toml"
        if not path.is_file():
            raise PromptPackageNotFoundError(
                f"Der Prompt-Satz {label!r} des Pakets {package_id!r} wurde nicht gefunden"
            )
        return load_package_file(path, package_id, package_version, _OPTIONAL_TASKS)


def _label(value: str) -> str:
    if value == DEFAULT_PROMPT_SET or not _LABEL.match(value):
        raise InvalidPromptPackageError(
            f"Der Satzname {value!r} ist ungültig (a-z, 0-9, _; nicht {DEFAULT_PROMPT_SET!r})"
        )
    return value


def _declared_version(path: Path) -> str:
    try:
        version = tomllib.loads(path.read_text(encoding="utf-8"))["package"]["version"]
    except (tomllib.TOMLDecodeError, OSError, UnicodeError, KeyError, TypeError) as error:
        raise InvalidPromptPackageError(
            f"{path}: Die Paketversion des Prompt-Satzes ist nicht lesbar"
        ) from error
    if not isinstance(version, str) or not version.strip():
        raise InvalidPromptPackageError(f"{path}: Die Paketversion muss Text sein")
    return version.strip()


__all__ = ["FilePromptSetCatalog"]
