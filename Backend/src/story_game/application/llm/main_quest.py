"""Provider-independent contracts of the two main-quest model calls."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


def _required(value: str, label: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError(f"{label} darf nicht leer sein")
    return value


def _prompts(values: tuple[str, ...]) -> tuple[str, ...]:
    prompts = tuple(prompt.strip() for prompt in values if prompt.strip())
    if not prompts:
        raise ValueError("Mindestens ein Systemprompt ist erforderlich")
    return prompts


class MainQuestOutcome(StrEnum):
    """What the narration does to the open main quest."""

    OPEN = "open"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class MainQuestCheckRequest:
    """The narration and the one quest; no player input and no world data."""

    system_prompts: tuple[str, ...]
    narrations: tuple[str, ...]
    """In a turn exactly the new one; a repeated check carries several."""
    title: str
    description: str
    owners: tuple[str, ...]
    language: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "system_prompts", _prompts(self.system_prompts))
        if not self.narrations:
            raise ValueError("Das Prüfen einer Quest braucht eine Erzählung")
        object.__setattr__(
            self,
            "narrations",
            tuple(_required(item, "Die Erzählung") for item in self.narrations),
        )
        for name in ("title", "description", "language"):
            object.__setattr__(self, name, _required(getattr(self, name), name))


@dataclass(frozen=True, slots=True)
class MainQuestVerdict:
    """The model's answer; a candidate until the shared approval accepts it."""

    outcome: MainQuestOutcome
    quote: str | None = None
    """The sentence of the narration that ends the quest; never set for ``open``."""

    def __post_init__(self) -> None:
        quote = (self.quote or "").strip() or None
        if self.outcome is MainQuestOutcome.OPEN:
            quote = None
        object.__setattr__(self, "quote", quote)


@dataclass(frozen=True, slots=True)
class MainQuestDerivationRequest:
    """What the next main quest is derived from, already rendered as text."""

    system_prompts: tuple[str, ...]
    configuration: str
    initial_prompt: str
    """Empty for a run that started without an opening."""
    story_state: str
    narration: str
    player_characters: tuple[str, ...] = ()
    ended_quests: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "system_prompts", _prompts(self.system_prompts))
        for name in ("configuration", "story_state", "narration"):
            object.__setattr__(self, name, _required(getattr(self, name), name))
        object.__setattr__(self, "initial_prompt", self.initial_prompt.strip())


__all__ = [
    "MainQuestCheckRequest",
    "MainQuestDerivationRequest",
    "MainQuestOutcome",
    "MainQuestVerdict",
]
