"""Provider-independent contracts for the initial structured WorldState call."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from story_game.domain import EntityKind, Gender, RelationKind


def _stripped_or_none(value: str | None) -> str | None:
    if value is None:
        return None
    return value.strip() or None


def _required(value: str, label: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError(f"{label} darf nicht leer sein")
    return value


class CandidateItemType(StrEnum):
    """What a proposed item is; only a thing of its own is stored."""

    THING = "thing"
    PART = "part"
    """Part or content of something else, e.g. the pages of a book."""
    EFFECT = "effect"
    """A smell, sound, light or force."""
    GESTURE = "gesture"
    """A touch, a look or a body part."""
    SCENERY = "scenery"
    """Only stands there and plays no role."""


class CandidateLifetime(StrEnum):
    """How long the model expects a new fact or condition to count.

    A condition is only momentary or permanent.
    """

    MOMENTARY = "momentary"
    """Only for this moment; the approval drops it."""
    SCENE = "scene"
    PERMANENT = "permanent"


@dataclass(frozen=True, slots=True)
class CandidateCondition:
    name: str
    lifetime: CandidateLifetime = CandidateLifetime.PERMANENT

    def __post_init__(self) -> None:
        object.__setattr__(self, "name", _required(self.name, "Der Zustandsname"))


@dataclass(frozen=True, slots=True)
class CandidateProfile:
    """What the model says about a character; unchecked, the approval decides.

    The fields are those of ``CharacterProfile``. Empty means the narration
    does not say.
    """

    age: str = ""
    gender: Gender | None = None
    appearance: str = ""
    background: str = ""
    traits: str = ""
    abilities: str = ""


@dataclass(frozen=True, slots=True)
class CandidateEntity:
    local_ref: str
    kind: EntityKind
    label: str
    description: str = ""
    conditions: tuple[CandidateCondition, ...] = ()
    aliases: tuple[str, ...] = ()
    evidence: str | None = None
    """Optional verbatim quote from the prose that justifies this proposal.

    Only turn extraction asks for it; initial extraction leaves it unset,
    because there is no earlier world its output could contradict.
    """
    same_as: str | None = None
    """Handle of the register entry the model says this entity already is.

    Unchecked model output; the approval decides. Only turn extraction asks for
    it, initial extraction never sets it.
    """
    item_type: CandidateItemType | None = None
    """The model's own classification of an item; ``None`` without an answer.

    Only turn extraction asks for it. It means nothing for other kinds.
    """
    profile: CandidateProfile | None = None
    """Only a character has one."""

    def __post_init__(self) -> None:
        object.__setattr__(self, "evidence", _stripped_or_none(self.evidence))
        object.__setattr__(self, "same_as", _stripped_or_none(self.same_as))
        object.__setattr__(self, "local_ref", _required(self.local_ref, "Die lokale Referenz"))
        object.__setattr__(self, "label", _required(self.label, "Die Bezeichnung"))
        object.__setattr__(self, "description", self.description.strip())
        aliases = tuple(alias.strip() for alias in self.aliases if alias.strip())
        if len(aliases) != len(set(aliases)):
            raise ValueError("Candidate-Aliase müssen eindeutig sein")
        object.__setattr__(self, "aliases", aliases)

    @property
    def is_no_thing(self) -> bool:
        """An item the model itself does not call a thing of its own."""
        return self.kind is EntityKind.ITEM and self.item_type not in (
            None,
            CandidateItemType.THING,
        )


@dataclass(frozen=True, slots=True)
class CandidateLink:
    source_ref: str
    target_ref: str
    kind: RelationKind
    quantity: int | None = None
    description: str = ""
    evidence: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "evidence", _stripped_or_none(self.evidence))
        object.__setattr__(self, "source_ref", _required(self.source_ref, "Die Quellreferenz"))
        object.__setattr__(self, "target_ref", _required(self.target_ref, "Die Zielreferenz"))
        if self.quantity is not None and self.quantity < 1:
            raise ValueError("Eine Candidate-Menge muss positiv sein")
        object.__setattr__(self, "description", self.description.strip())


@dataclass(frozen=True, slots=True)
class CandidateFact:
    statement: str
    subject_ref: str | None = None
    evidence: str | None = None
    lifetime: CandidateLifetime = CandidateLifetime.PERMANENT

    def __post_init__(self) -> None:
        object.__setattr__(self, "evidence", _stripped_or_none(self.evidence))
        object.__setattr__(self, "statement", _required(self.statement, "Der Fakt"))
        if self.subject_ref is not None:
            object.__setattr__(
                self,
                "subject_ref",
                _required(self.subject_ref, "Die Subjektreferenz"),
            )


@dataclass(frozen=True, slots=True)
class WorldInitializationCandidate:
    entities: tuple[CandidateEntity, ...] = ()
    links: tuple[CandidateLink, ...] = ()
    facts: tuple[CandidateFact, ...] = ()
    scene_refs: tuple[str, ...] = ()
    """Local references to the locations the opening is set in, primary first.

    Separate from the location links: those say where an entity is, this says
    where the narration looks. The Application maps them to stable IDs and
    rejects references that are unknown, duplicated, or not locations.
    """
    suggested_title: str = ""
    """A short, model-proposed title for the opening scene/story.

    A pure display suggestion, not canonical: the Application normalizes and
    may replace it (see ``initial_world_extraction.py``) before it is ever
    shown to a caller. May be blank if the model omitted or emptied it.
    """

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "scene_refs",
            tuple(
                _required(reference, "Die Schauplatzreferenz")
                for reference in self.scene_refs
            ),
        )
        object.__setattr__(self, "suggested_title", self.suggested_title.strip())


@dataclass(frozen=True, slots=True)
class InitialWorldExtractionRequest:
    """Prepared initial extraction context without prompt or canonical state.

    Deliberately carries no player-character seed: the model extracts every
    narratively established character the same way, without any reserved
    reference for "the" player. Which extracted character (if any) becomes
    player-controlled is an Application decision made after extraction, at
    proposal-confirmation time — see ``propose_game_run.py`` and
    ``confirm_game_run_proposal.py``.
    """

    system_prompts: tuple[str, ...]
    opening_narration: str
    language: str
    perspective: str
    control_mode: str

    def __post_init__(self) -> None:
        prompts = tuple(prompt.strip() for prompt in self.system_prompts if prompt.strip())
        if not prompts:
            raise ValueError("Mindestens ein Extraction-Systemprompt ist erforderlich")
        object.__setattr__(self, "system_prompts", prompts)
        for name, label in (
            ("opening_narration", "Die Eröffnungsprosa"),
            ("language", "Die Sprache"),
            ("perspective", "Die Perspektive"),
            ("control_mode", "Der Control Mode"),
        ):
            object.__setattr__(self, name, _required(getattr(self, name), label))
