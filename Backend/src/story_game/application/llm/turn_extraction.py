"""Provider-independent contracts for the structured turn-extraction call.

This call compares new prose against a world that already exists; at game start
that world is empty. Existing objects are therefore addressed through short handles
that the extraction projection hands out for one turn, while genuinely new
objects use local references. Neither
form is a stable ID: the Application resolves both, and only after successful
validation does anything receive one.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .initial_extraction import (
    CandidateCondition,
    CandidateEntity,
    CandidateFact,
    CandidateKnowledge,
    CandidateLink,
    CandidateProfile,
)


def _required(value: str, label: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError(f"{label} darf nicht leer sein")
    return value


def _stripped_or_none(value: str | None) -> str | None:
    if value is None:
        return None
    return value.strip() or None


class ExtractionPart(StrEnum):
    """One question a turn extraction call may be asked."""

    ENTITIES = "entities"
    """Who, what and where to: new, changed and used-up entities and the scene.

    The scene belongs here because only this call knows the places it creates.
    """
    RELATIONS = "relations"
    """Where and with whom: links."""
    FACTS = "facts"
    """What holds now."""


PART_AREAS: dict[ExtractionPart, tuple[str, ...]] = {
    ExtractionPart.ENTITIES: (
        "new_entities",
        "entity_updates",
        "deactivated_entities",
        "scene",
    ),
    ExtractionPart.RELATIONS: ("added_links", "removed_links"),
    ExtractionPart.FACTS: (
        "added_facts",
        "removed_facts",
        "knowledge",
        "forgotten_knowledge",
    ),
}
"""The areas of ``TurnChangeCandidate`` each part owns."""


@dataclass(frozen=True, slots=True)
class CandidateRemoval:
    """One object the narration retired, addressed by its turn handle.

    Structured rather than a bare handle so a removal can carry its own
    justification. Removals are where that matters most: prose usually implies
    them rather than stating them.
    """

    handle: str
    evidence: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "handle", _required(self.handle, "Das Handle"))
        object.__setattr__(self, "evidence", _stripped_or_none(self.evidence))


@dataclass(frozen=True, slots=True)
class CandidateSceneReference:
    """One location the narration looks at after this turn."""

    reference: str
    evidence: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "reference", _required(self.reference, "Die Schauplatzreferenz")
        )
        object.__setattr__(self, "evidence", _stripped_or_none(self.evidence))


@dataclass(frozen=True, slots=True)
class CandidateEntityUpdate:
    """A change to an entity that already exists.

    Kind and description stay out on purpose: the domain forbids changing an
    entity's kind, and the description says what it is and stays. Conditions
    change one by one; a profile only fills the empty fields of a character.
    """

    handle: str
    new_conditions: tuple[CandidateCondition, ...] = ()
    ended_conditions: tuple[str, ...] = ()
    """Names of existing conditions that no longer apply."""
    aliases: tuple[str, ...] | None = None
    evidence: str | None = None
    profile: CandidateProfile | None = None
    new_name: str = ""
    """The proper name the narration states for a character known by another
    label; empty without one."""

    def __post_init__(self) -> None:
        object.__setattr__(self, "evidence", _stripped_or_none(self.evidence))
        object.__setattr__(self, "handle", _required(self.handle, "Das Handle"))
        object.__setattr__(self, "new_name", self.new_name.strip())
        object.__setattr__(
            self,
            "ended_conditions",
            tuple(name.strip() for name in self.ended_conditions if name.strip()),
        )
        if self.aliases is not None:
            aliases = tuple(alias.strip() for alias in self.aliases if alias.strip())
            if len(aliases) != len(set(aliases)):
                raise ValueError("Aliase einer Entität müssen eindeutig sein")
            object.__setattr__(self, "aliases", aliases)


@dataclass(frozen=True, slots=True)
class TurnChangeCandidate:
    """One untrusted delta proposed for a single turn.

    Carries only handles and local references, never stable IDs and never
    approved operations.
    """

    new_entities: tuple[CandidateEntity, ...] = ()
    entity_updates: tuple[CandidateEntityUpdate, ...] = ()
    added_links: tuple[CandidateLink, ...] = ()
    removed_links: tuple[CandidateRemoval, ...] = ()
    added_facts: tuple[CandidateFact, ...] = ()
    removed_facts: tuple[CandidateRemoval, ...] = ()
    deactivated_entities: tuple[CandidateRemoval, ...] = ()
    """Items the narration used up or destroyed; they stay as history."""
    scene: tuple[CandidateSceneReference, ...] = ()
    """Where the narration looks after this turn, most relevant first."""
    knowledge: tuple[CandidateKnowledge, ...] = ()
    """Who knows or learns which fact, one figure and one fact per entry."""
    forgotten_knowledge: tuple[CandidateKnowledge, ...] = ()
    """Who the narration shows to have forgotten which fact."""


@dataclass(frozen=True, slots=True)
class TurnExtractionRequest:
    """Prepared comparison request: what happened, against what already holds."""

    system_prompts: tuple[str, ...]
    narration: str
    world_state: str
    language: str
    with_evidence: bool = True
    """Whether the model is asked to justify each change with a quote.

    Justifications are what makes an automatic plausibility check and any later
    display possible, but they cost output tokens — the slowest resource
    locally and the priciest against a paid API. Deciding to ask is an
    application concern; the adapter only renders the matching schema.
    """
    parts: tuple[ExtractionPart, ...] = tuple(ExtractionPart)
    """What this call is asked for; the other areas of its result stay empty."""

    def __post_init__(self) -> None:
        if not self.parts:
            raise ValueError("Mindestens ein Teil ist erforderlich")
        prompts = tuple(prompt.strip() for prompt in self.system_prompts if prompt.strip())
        if not prompts:
            raise ValueError("Mindestens ein Extraction-Systemprompt ist erforderlich")
        object.__setattr__(self, "system_prompts", prompts)
        for name, label in (
            ("narration", "Die Erzählung"),
            ("world_state", "Der Weltausschnitt"),
            ("language", "Die Sprache"),
        ):
            object.__setattr__(self, name, _required(getattr(self, name), label))


__all__ = [
    "CandidateEntityUpdate",
    "CandidateRemoval",
    "CandidateSceneReference",
    "ExtractionPart",
    "PART_AREAS",
    "TurnChangeCandidate",
    "TurnExtractionRequest",
]
