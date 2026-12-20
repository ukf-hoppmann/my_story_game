"""Values of the prompt sets: several prompt texts of one package version.

A *version* fixes the structure of a package (which tasks, categories and
directives exist). A *set* is one concrete text of that structure, named by a
label. The original text of the version is the set ``default``.
"""

from __future__ import annotations

from dataclasses import dataclass

DEFAULT_PROMPT_SET = "default"
"""The set that is the version itself: the original ``<version>.toml``."""

_SEPARATOR = "@"


def stored_package_version(version: str, label: str) -> str:
    """The key under which the prompt store keeps a set; the default keeps the plain version."""
    return version if label == DEFAULT_PROMPT_SET else f"{version}{_SEPARATOR}{label}"


def split_stored_version(stored: str) -> tuple[str, str]:
    """Inverse of :func:`stored_package_version`: ``(version, label)``."""
    version, separator, label = stored.partition(_SEPARATOR)
    return (version, label) if separator else (stored, DEFAULT_PROMPT_SET)


@dataclass(frozen=True, slots=True)
class PromptSetReference:
    """One shipped set: a label of one version of one package."""

    package_id: str
    package_version: str
    label: str


@dataclass(frozen=True, slots=True)
class PromptSetInfo:
    """A selectable set and whether it can be switched to."""

    label: str
    is_active: bool
    missing_options: tuple[str, ...]
    """Option keys of the default set this set lacks; any makes it unselectable."""


@dataclass(frozen=True, slots=True)
class PromptSetOverview:
    active: str
    sets: tuple[PromptSetInfo, ...]
    """The default first, then the stored sets by label."""


__all__ = [
    "DEFAULT_PROMPT_SET",
    "PromptSetInfo",
    "PromptSetOverview",
    "PromptSetReference",
    "split_stored_version",
    "stored_package_version",
]
