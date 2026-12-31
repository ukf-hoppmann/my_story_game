"""Canonical world-state entities for the narrative core."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from enum import StrEnum
from typing import TYPE_CHECKING

from .character_profile import CharacterProfile
from .errors import (
    ChangeRejectedError,
    InvalidReferenceError,
    InvariantCode,
    ValidationError,
)
from .value_objects import (
    ActorRole,
    EntityKind,
    GoalKind,
    GoalStatus,
    InactiveReason,
    RelationKind,
    StableId,
    StorySequence,
    Visibility,
)

if TYPE_CHECKING:
    from .changes import EditCharacter, StateOperation


def _require_text(value: str, field_name: str) -> str:
    value = value.strip()
    if not value:
        raise ValidationError(f"{field_name} darf nicht leer sein")
    return value


def distinct_aliases(label: str, aliases: Iterable[str]) -> tuple[str, ...]:
    """``aliases`` in order, without blanks, the label and repeated names; case
    does not count."""
    seen = {label.strip().casefold()}
    kept: list[str] = []
    for alias in aliases:
        key = alias.strip().casefold()
        if key and key not in seen:
            seen.add(key)
            kept.append(alias.strip())
    return tuple(kept)


def _gives_the_name(entity: WorldEntity, current: WorldEntity) -> bool:
    """Whether the new label is the one name a turn may give a character."""
    return (
        current.kind is EntityKind.CHARACTER
        and not current.profile.name_settled
        and entity.profile.name_settled
        and current.label in entity.aliases
    )


def _unique_ids(items: tuple[object, ...], field_name: str) -> None:
    seen: set[object] = set()
    for item in items:
        item_id = getattr(item, "id", None)
        if item_id in seen:
            raise ValidationError(
                f"{field_name} müssen eindeutige IDs besitzen",
                code=InvariantCode.DUPLICATE_ID,
                subject_id=item_id,
            )
        seen.add(item_id)


@dataclass(frozen=True, slots=True)
class ActorProfile:
    """Role information for a world entity that can act or know facts."""

    role: ActorRole


@dataclass(frozen=True, slots=True)
class Condition:
    """A current narrative condition without RPG-specific mechanics."""

    name: str
    description: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "name", _require_text(self.name, "Der Zustandsname"))
        object.__setattr__(self, "description", self.description.strip())


@dataclass(frozen=True, slots=True)
class WorldEntity:
    """Stable identity and current narrative profile of a world object."""

    id: StableId
    kind: EntityKind
    label: str
    description: str = ""
    actor: ActorProfile | None = None
    conditions: tuple[Condition, ...] = ()
    aliases: tuple[str, ...] = ()
    inactive_at: StorySequence | None = None
    """Story sequence from which the entity is history only; ``None`` = active."""
    profile: CharacterProfile = CharacterProfile()
    """Only characters have one; empty for every other kind."""
    active_since: StorySequence | None = None
    """Story sequence since which the entity is active (the opening is 1);
    ``None``: from before this was stored, so it counts as old."""
    inactive_reason: InactiveReason | None = None
    """Why it is inactive; ``None`` while active or when it left before this was
    stored."""

    def __post_init__(self) -> None:
        object.__setattr__(self, "label", _require_text(self.label, "Die Bezeichnung"))
        object.__setattr__(self, "description", self.description.strip())
        aliases = tuple(alias.strip() for alias in self.aliases if alias.strip())
        if len(aliases) != len(set(aliases)):
            raise ValidationError(
                "Aliase einer Entität müssen eindeutig sein",
                code=InvariantCode.ENTITY_ALIAS_DUPLICATE,
                subject_id=self.id,
            )
        object.__setattr__(self, "aliases", aliases)
        if self.actor is not None and self.kind not in {
            EntityKind.CHARACTER,
            EntityKind.CREATURE,
            EntityKind.FACTION,
        }:
            raise ValidationError(
                "Nur Charaktere, Kreaturen und Fraktionen können Akteure sein",
                code=InvariantCode.ENTITY_ACTOR_KIND,
                subject_id=self.id,
            )
        if self.kind is not EntityKind.CHARACTER and self.profile != CharacterProfile():
            raise ValidationError(
                "Nur Charaktere haben einen Steckbrief",
                code=InvariantCode.ENTITY_PROFILE_KIND,
                subject_id=self.id,
            )

    @property
    def is_actor(self) -> bool:
        return self.actor is not None


@dataclass(frozen=True, slots=True)
class EntityLink:
    """A typed, current relationship between two world entities."""

    id: StableId
    source_id: StableId
    target_id: StableId
    kind: RelationKind
    visibility: Visibility = field(default_factory=Visibility.public)
    quantity: int | None = None
    description: str = ""

    def __post_init__(self) -> None:
        if self.source_id == self.target_id:
            raise ValidationError(
                "Eine Entitätsbeziehung darf nicht auf sich selbst zeigen",
                code=InvariantCode.LINK_SELF_REFERENCE,
                subject_id=self.id,
            )
        if self.quantity is not None:
            if self.quantity < 1:
                raise ValidationError(
                    "Eine Beziehungsmenge muss positiv sein",
                    code=InvariantCode.LINK_QUANTITY_NOT_POSITIVE,
                    subject_id=self.id,
                )
            if self.kind not in {RelationKind.POSSESSES, RelationKind.CONTAINS}:
                raise ValidationError(
                    "Mengen sind nur für Besitz- und Behälterbeziehungen erlaubt",
                    code=InvariantCode.LINK_QUANTITY_KIND,
                    subject_id=self.id,
                )
        object.__setattr__(self, "description", self.description.strip())


class FactLifetime(StrEnum):
    """How long a fact counts."""

    PERMANENT = "permanent"
    SCENE = "scene"
    """Until the scene changes; then the fact is history."""


@dataclass(frozen=True, slots=True)
class Fact:
    """A confirmed canonical statement about the story world."""

    id: StableId
    statement: str
    visibility: Visibility = field(default_factory=Visibility.public)
    subject_id: StableId | None = None
    inactive_at: StorySequence | None = None
    """Story sequence from which the fact is history only; ``None`` = active."""
    lifetime: FactLifetime = FactLifetime.PERMANENT
    active_since: StorySequence | None = None
    """Story sequence since which the fact is active (the opening is 1);
    ``None``: from before this was stored, so it counts as old."""

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "statement", _require_text(self.statement, "Eine Tatsache")
        )


@dataclass(frozen=True, slots=True)
class KnowledgeEntry:
    """The fact-knowledge relation for one actor."""

    actor_id: StableId
    fact_id: StableId
    learned_at: StorySequence
    forgotten_at: StorySequence | None = None

    def __post_init__(self) -> None:
        if self.forgotten_at is not None and self.forgotten_at < self.learned_at:
            raise ValidationError(
                "Ein Vergessenszeitpunkt darf nicht vor dem Lernzeitpunkt liegen",
                code=InvariantCode.KNOWLEDGE_TIME_ORDER,
                subject_id=self.fact_id,
            )


@dataclass(frozen=True, slots=True)
class WorldRule:
    """A confirmed rule or boundary of the fictional world."""

    id: StableId
    statement: str
    visibility: Visibility = field(default_factory=Visibility.public)

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "statement", _require_text(self.statement, "Eine Weltregel")
        )


MAX_GOAL_STAGES = 3
MAX_GOAL_STAGE_TARGET = 5


@dataclass(frozen=True, slots=True)
class GoalStageEntry:
    """One counted thing: what was achieved and in which turn."""

    name: str
    counted_at: StorySequence

    def __post_init__(self) -> None:
        name = self.name.strip()
        if not name:
            raise ValidationError(
                "Ein gezählter Eintrag braucht einen Namen",
                code=InvariantCode.GOAL_STAGES_INVALID,
            )
        object.__setattr__(self, "name", name)


@dataclass(frozen=True, slots=True)
class GoalStage:
    """What has to be achieved, how often, and what is counted already."""

    text: str
    target: int = 1
    entries: tuple[GoalStageEntry, ...] = ()

    def __post_init__(self) -> None:
        text = self.text.strip()
        if not text or not 1 <= self.target <= MAX_GOAL_STAGE_TARGET:
            raise ValidationError(
                "Eine Etappe braucht einen Text und eine Anzahl von 1 bis "
                f"{MAX_GOAL_STAGE_TARGET}",
                code=InvariantCode.GOAL_STAGES_INVALID,
            )
        object.__setattr__(self, "text", text)
        if len(self.entries) > self.target:
            raise ValidationError(
                "Eine Etappe hat nie mehr Einträge als ihre Anzahl",
                code=InvariantCode.GOAL_STAGE_FULL,
            )

    @property
    def full(self) -> bool:
        return len(self.entries) == self.target


def all_stages_full(stages: tuple[GoalStage, ...]) -> bool:
    """Exactly then a goal is completed."""
    return all(stage.full for stage in stages)


@dataclass(frozen=True, slots=True)
class Goal:
    """A main or side objective in the structured canonical game state."""

    id: StableId
    kind: GoalKind
    title: str
    description: str
    status: GoalStatus = GoalStatus.OPEN
    owner_entity_ids: tuple[StableId, ...] = ()
    """The player characters the goal belongs to; empty: to the story."""
    started_at: StorySequence | None = None
    """Story sequence the goal began with; ``None``: with the opening."""
    ended_at: StorySequence | None = None
    """Set exactly while the goal is not open."""
    stages: tuple[GoalStage, ...] = ()
    """One to three; left out, the goal is one stage named like its title."""

    @property
    def stages_complete(self) -> bool:
        return all_stages_full(self.stages)

    def __post_init__(self) -> None:
        object.__setattr__(self, "title", _require_text(self.title, "Der Zieltitel"))
        object.__setattr__(
            self, "description", _require_text(self.description, "Die Zielbeschreibung")
        )
        if len(self.owner_entity_ids) != len(set(self.owner_entity_ids)):
            raise ValidationError(
                "Zielreferenzen müssen eindeutig sein",
                code=InvariantCode.GOAL_REFERENCE_DUPLICATE,
                subject_id=self.id,
            )
        if (self.ended_at is None) != (self.status is GoalStatus.OPEN):
            raise ValidationError(
                "Genau ein beendetes Ziel hat ein Ende",
                code=InvariantCode.GOAL_PERIOD_INVALID,
                subject_id=self.id,
            )
        if (
            self.ended_at is not None
            and self.started_at is not None
            and self.ended_at < self.started_at
        ):
            raise ValidationError(
                "Ein Ziel darf nicht vor seinem Beginn enden",
                code=InvariantCode.GOAL_PERIOD_INVALID,
                subject_id=self.id,
            )
        self._check_stages()

    def _check_stages(self) -> None:
        completed = self.status is GoalStatus.COMPLETED
        if not self.stages:
            counted: tuple[GoalStageEntry, ...] = ()
            if completed and self.ended_at is not None:
                counted = (GoalStageEntry(self.title, self.ended_at),)
            object.__setattr__(self, "stages", (GoalStage(self.title, 1, counted),))
        if len(self.stages) > MAX_GOAL_STAGES:
            raise ValidationError(
                f"Ein Ziel hat höchstens {MAX_GOAL_STAGES} Etappen",
                code=InvariantCode.GOAL_STAGES_INVALID,
                subject_id=self.id,
            )
        if completed != all_stages_full(self.stages):
            raise ValidationError(
                "Genau ein erledigtes Ziel hat alle Etappen voll",
                code=InvariantCode.GOAL_COMPLETION_INVALID,
                subject_id=self.id,
            )


@dataclass(frozen=True, slots=True)
class WorldState:
    """Canonical world data with referential and relationship invariants."""

    entities: tuple[WorldEntity, ...] = ()
    links: tuple[EntityLink, ...] = ()
    facts: tuple[Fact, ...] = ()
    knowledge: tuple[KnowledgeEntry, ...] = ()
    rules: tuple[WorldRule, ...] = ()
    goals: tuple[Goal, ...] = ()
    scene_location_ids: tuple[StableId, ...] = ()
    """Where the narration currently looks, most relevant location first.

    This is a separate statement from the ``LOCATED_IN`` links: those say where
    an entity *is*, the scene says where the story is being told. Director
    control may narrate a scene the controlled character is not part of, so the
    scene must not be derived from any entity's location.
    """

    def __post_init__(self) -> None:
        _unique_ids(self.entities, "Entitäten")
        _unique_ids(self.links, "Beziehungen")
        _unique_ids(self.facts, "Fakten")
        _unique_ids(self.rules, "Weltregeln")
        _unique_ids(self.goals, "Ziele")

        entities = {entity.id: entity for entity in self.entities}
        facts = {fact.id: fact for fact in self.facts}
        knowledge_keys: set[tuple[StableId, StableId]] = set()
        location_sources: set[StableId] = set()
        possession_targets: set[StableId] = set()

        for link in self.links:
            source = entities.get(link.source_id)
            target = entities.get(link.target_id)
            if source is None or target is None:
                raise InvalidReferenceError(
                    "Eine Beziehung muss auf vorhandene Entitäten verweisen",
                    code=InvariantCode.LINK_UNKNOWN_ENTITY,
                    subject_id=link.id,
                )
            if link.kind is RelationKind.LOCATED_IN:
                if target.kind is not EntityKind.LOCATION:
                    raise ValidationError(
                        "Eine Aufenthaltsbeziehung muss auf einen Ort zeigen",
                        code=InvariantCode.LOCATED_IN_TARGET_NOT_LOCATION,
                        subject_id=link.id,
                    )
                if link.source_id in location_sources:
                    raise ValidationError(
                        "Eine Entität darf nur einen aktuellen Aufenthaltsort besitzen",
                        code=InvariantCode.LOCATED_IN_DUPLICATE,
                        subject_id=link.id,
                    )
                location_sources.add(link.source_id)
            elif link.kind is RelationKind.POSSESSES:
                if not source.is_actor:
                    raise ValidationError(
                        "Nur Akteure können Gegenstände besitzen",
                        code=InvariantCode.POSSESSES_SOURCE_NOT_ACTOR,
                        subject_id=link.id,
                    )
                if target.kind is not EntityKind.ITEM:
                    raise ValidationError(
                        "Besitzbeziehungen müssen auf Gegenstände zeigen",
                        code=InvariantCode.POSSESSES_TARGET_NOT_ITEM,
                        subject_id=link.id,
                    )
                if target.id in possession_targets:
                    raise ValidationError(
                        "Ein Gegenstand darf nur einen aktuellen Besitzer besitzen",
                        code=InvariantCode.POSSESSES_DUPLICATE_OWNER,
                        subject_id=link.id,
                    )
                possession_targets.add(target.id)
            elif link.kind is RelationKind.CONTAINS and target.kind is EntityKind.LOCATION:
                raise ValidationError(
                    "Ein Ort kann nicht in einem Gegenstand enthalten sein",
                    code=InvariantCode.CONTAINS_LOCATION_IN_ITEM,
                    subject_id=link.id,
                )
            elif link.kind is RelationKind.MEMBER_OF:
                if target.kind is not EntityKind.FACTION:
                    raise ValidationError(
                        "Zugehörigkeitsbeziehungen müssen auf Fraktionen zeigen",
                        code=InvariantCode.MEMBER_OF_TARGET_NOT_FACTION,
                        subject_id=link.id,
                    )
            elif link.kind is RelationKind.KNOWS:
                if not source.is_actor or not target.is_actor:
                    raise ValidationError(
                        "Bekanntschaften benötigen zwei Akteure",
                        code=InvariantCode.KNOWS_REQUIRES_ACTORS,
                        subject_id=link.id,
                    )

        for fact in self.facts:
            if fact.subject_id is not None and fact.subject_id not in entities:
                raise InvalidReferenceError(
                    "Eine Tatsache muss auf eine vorhandene Entität verweisen",
                    code=InvariantCode.FACT_UNKNOWN_SUBJECT,
                    subject_id=fact.id,
                )

        for entry in self.knowledge:
            if entry.actor_id not in entities or not entities[entry.actor_id].is_actor:
                raise InvalidReferenceError(
                    "Wissen muss einem vorhandenen Akteur zugeordnet sein",
                    code=InvariantCode.KNOWLEDGE_ACTOR_INVALID,
                    subject_id=entry.actor_id,
                )
            if entry.fact_id not in facts:
                raise InvalidReferenceError(
                    "Wissen muss auf eine vorhandene Tatsache verweisen",
                    code=InvariantCode.KNOWLEDGE_UNKNOWN_FACT,
                    subject_id=entry.fact_id,
                )
            key = (entry.actor_id, entry.fact_id)
            if key in knowledge_keys:
                raise ValidationError(
                    "Ein Akteur darf denselben Fakt nur einmal als Wissen besitzen",
                    code=InvariantCode.KNOWLEDGE_DUPLICATE,
                    subject_id=entry.fact_id,
                )
            knowledge_keys.add(key)

        open_main_quest = False
        for goal in self.goals:
            if not set(goal.owner_entity_ids).issubset(entities):
                raise InvalidReferenceError(
                    "Ein Ziel muss auf vorhandene Entitäten verweisen",
                    code=InvariantCode.GOAL_UNKNOWN_ENTITY,
                    subject_id=goal.id,
                )
            for owner_id in goal.owner_entity_ids:
                actor = entities[owner_id].actor
                if actor is None or actor.role is not ActorRole.PLAYER:
                    raise ValidationError(
                        "Ein Ziel kann nur Spielerfiguren gehören",
                        code=InvariantCode.GOAL_OWNER_NOT_PLAYER,
                        subject_id=goal.id,
                    )
            if goal.kind is GoalKind.MAIN and goal.status is GoalStatus.OPEN:
                if open_main_quest:
                    raise ValidationError(
                        "Es kann nur eine Hauptquest offen sein",
                        code=InvariantCode.GOAL_MAIN_ALREADY_OPEN,
                        subject_id=goal.id,
                    )
                open_main_quest = True

        if len(self.scene_location_ids) != len(set(self.scene_location_ids)):
            raise ValidationError(
                "Schauplätze einer Szene müssen eindeutig sein",
                code=InvariantCode.SCENE_DUPLICATE,
            )
        for location_id in self.scene_location_ids:
            location = entities.get(location_id)
            if location is None:
                raise InvalidReferenceError(
                    "Ein Schauplatz muss auf eine vorhandene Entität verweisen",
                    code=InvariantCode.SCENE_UNKNOWN_ENTITY,
                    subject_id=location_id,
                )
            if location.kind is not EntityKind.LOCATION:
                raise ValidationError(
                    "Ein Schauplatz muss ein Ort sein",
                    code=InvariantCode.SCENE_NOT_LOCATION,
                    subject_id=location_id,
                )

    def primary_scene_location(self) -> StableId | None:
        """Return the location the narration currently focuses on, if any."""
        return self.scene_location_ids[0] if self.scene_location_ids else None

    def entity(self, entity_id: StableId) -> WorldEntity:
        for entity in self.entities:
            if entity.id == entity_id:
                return entity
        raise InvalidReferenceError(
            f"Unbekannte Entität: {entity_id}",
            code=InvariantCode.ENTITY_UNKNOWN,
            subject_id=entity_id,
        )

    def goal(self, goal_id: StableId) -> Goal:
        for goal in self.goals:
            if goal.id == goal_id:
                return goal
        raise InvalidReferenceError(
            f"Unbekanntes Ziel: {goal_id}",
            code=InvariantCode.GOAL_UNKNOWN,
            subject_id=goal_id,
        )

    def add_goal(self, goal: Goal) -> WorldState:
        if any(existing.id == goal.id for existing in self.goals):
            raise ValidationError(
                f"Die Ziel-ID existiert bereits: {goal.id}",
                code=InvariantCode.DUPLICATE_ID,
                subject_id=goal.id,
            )
        return replace(self, goals=(*self.goals, goal))

    def update_goal(self, goal: Goal) -> WorldState:
        if not any(existing.id == goal.id for existing in self.goals):
            raise InvalidReferenceError(
                f"Unbekanntes Ziel: {goal.id}",
                code=InvariantCode.GOAL_UNKNOWN,
                subject_id=goal.id,
            )
        return replace(
            self,
            goals=tuple(
                goal if existing.id == goal.id else existing for existing in self.goals
            ),
        )

    def fact(self, fact_id: StableId) -> Fact:
        for fact in self.facts:
            if fact.id == fact_id:
                return fact
        raise InvalidReferenceError(
            f"Unbekannte Tatsache: {fact_id}",
            code=InvariantCode.FACT_UNKNOWN,
            subject_id=fact_id,
        )

    def _require_active_entity(self, entity_id: StableId) -> None:
        if self.entity(entity_id).inactive_at is not None:
            raise ValidationError(
                f"Die Entität ist nicht mehr aktiv: {entity_id}",
                code=InvariantCode.INACTIVE_REFERENCED,
                subject_id=entity_id,
            )

    def _require_active_fact(self, fact_id: StableId) -> None:
        if self.fact(fact_id).inactive_at is not None:
            raise ValidationError(
                f"Die Tatsache ist nicht mehr aktiv: {fact_id}",
                code=InvariantCode.INACTIVE_REFERENCED,
                subject_id=fact_id,
            )

    @property
    def active_entities(self) -> tuple[WorldEntity, ...]:
        return tuple(item for item in self.entities if item.inactive_at is None)

    @property
    def active_facts(self) -> tuple[Fact, ...]:
        """Facts that still count; a fact on an inactive entity is hidden too."""
        inactive = {item.id for item in self.entities if item.inactive_at is not None}
        return tuple(
            item
            for item in self.facts
            if item.inactive_at is None and item.subject_id not in inactive
        )

    @property
    def active_links(self) -> tuple[EntityLink, ...]:
        inactive = {item.id for item in self.entities if item.inactive_at is not None}
        return tuple(
            link
            for link in self.links
            if link.source_id not in inactive and link.target_id not in inactive
        )

    @property
    def active_knowledge(self) -> tuple[KnowledgeEntry, ...]:
        facts = {item.id for item in self.active_facts}
        actors = {item.id for item in self.active_entities}
        return tuple(
            entry
            for entry in self.knowledge
            if entry.fact_id in facts
            and entry.actor_id in actors
            and entry.forgotten_at is None
        )

    def deactivate_fact(self, fact_id: StableId, at: StorySequence) -> WorldState:
        fact = self.fact(fact_id)
        if fact.inactive_at is not None:
            raise ValidationError(
                f"Die Tatsache ist bereits nicht mehr aktiv: {fact_id}",
                code=InvariantCode.ALREADY_INACTIVE,
                subject_id=fact_id,
            )
        return self._replace_fact(replace(fact, inactive_at=at))

    def reactivate_fact(
        self, fact_id: StableId, since: StorySequence | None = None
    ) -> WorldState:
        fact = self.fact(fact_id)
        if fact.inactive_at is None:
            raise ValidationError(
                f"Die Tatsache ist nicht inaktiv: {fact_id}",
                code=InvariantCode.NOT_INACTIVE,
                subject_id=fact_id,
            )
        return self._replace_fact(replace(fact, inactive_at=None, active_since=since))

    def set_fact_visibility(
        self, fact_id: StableId, visibility: Visibility
    ) -> WorldState:
        return self._replace_fact(replace(self.fact(fact_id), visibility=visibility))

    def deactivate_entity(
        self,
        entity_id: StableId,
        at: StorySequence,
        reason: InactiveReason | None = None,
    ) -> WorldState:
        entity = self.entity(entity_id)
        if entity.inactive_at is not None:
            raise ValidationError(
                f"Die Entität ist bereits nicht mehr aktiv: {entity_id}",
                code=InvariantCode.ALREADY_INACTIVE,
                subject_id=entity_id,
            )
        if entity_id in self.scene_location_ids:
            raise ValidationError(
                "Ein Schauplatz der Szene kann nicht deaktiviert werden",
                code=InvariantCode.SCENE_LOCATION_INACTIVE,
                subject_id=entity_id,
            )
        return self._replace_entity(
            replace(entity, inactive_at=at, inactive_reason=reason)
        )

    def reactivate_entity(
        self, entity_id: StableId, since: StorySequence | None = None
    ) -> WorldState:
        entity = self.entity(entity_id)
        if entity.inactive_at is None:
            raise ValidationError(
                f"Die Entität ist nicht inaktiv: {entity_id}",
                code=InvariantCode.NOT_INACTIVE,
                subject_id=entity_id,
            )
        return self._replace_entity(
            replace(
                entity, inactive_at=None, inactive_reason=None, active_since=since
            )
        )

    def _replace_fact(self, fact: Fact) -> WorldState:
        return replace(
            self,
            facts=tuple(fact if item.id == fact.id else item for item in self.facts),
        )

    def _replace_entity(self, entity: WorldEntity) -> WorldState:
        return replace(
            self,
            entities=tuple(
                entity if item.id == entity.id else item for item in self.entities
            ),
        )

    def add_entity(self, entity: WorldEntity) -> WorldState:
        if any(existing.id == entity.id for existing in self.entities):
            raise ValidationError(
                f"Die Entitäts-ID existiert bereits: {entity.id}",
                code=InvariantCode.DUPLICATE_ID,
                subject_id=entity.id,
            )
        return replace(self, entities=(*self.entities, entity))

    def update_entity(self, entity: WorldEntity) -> WorldState:
        current = self.entity(entity.id)
        self._require_active_entity(entity.id)
        if current.kind is not entity.kind:
            raise ValidationError(
                "Der Typ einer stabilen Entität darf nicht wechseln",
                code=InvariantCode.ENTITY_KIND_CHANGE,
                subject_id=entity.id,
            )
        if entity.label != current.label and not _gives_the_name(entity, current):
            raise ValidationError(
                "Ein Zug gibt nur einer Figur einmal ihren Namen und behält die "
                "alte Bezeichnung als Alias",
                code=InvariantCode.ENTITY_LABEL_CHANGE,
                subject_id=entity.id,
            )
        if not entity.profile.keeps(current.profile):
            raise ValidationError(
                "Eine ausgefüllte Angabe im Steckbrief ändert nur der Nutzer",
                code=InvariantCode.ENTITY_PROFILE_CHANGE,
                subject_id=entity.id,
            )
        return self._replace_entity(entity)

    def edit_character(self, edit: EditCharacter) -> WorldState:
        """Replace what the user may change about a character, outside a turn.

        A new name is settled with that; the former one stays only when the user
        lists it as an alias."""
        current = self.entity(edit.entity_id)
        self._require_active_entity(edit.entity_id)
        label = current.label if edit.name is None else " ".join(edit.name.split())
        aliases = current.aliases if edit.aliases is None else edit.aliases
        return self._replace_entity(
            replace(
                current,
                label=label,
                description=edit.description,
                aliases=distinct_aliases(label, aliases),
                profile=replace(
                    edit.profile,
                    edited_by_user=True,
                    name_settled=current.profile.name_settled or label != current.label,
                ),
            )
        )

    def with_user_edits_of(self, newer: WorldState) -> WorldState:
        """This world, but characters the user edited in ``newer`` as they are there."""
        edited = {
            item.id: item for item in newer.entities if item.profile.edited_by_user
        }
        return replace(
            self,
            entities=tuple(
                replace(
                    item,
                    label=edited[item.id].label,
                    aliases=edited[item.id].aliases,
                    description=edited[item.id].description,
                    profile=edited[item.id].profile,
                )
                if item.id in edited
                else item
                for item in self.entities
            ),
        )

    def add_link(self, link: EntityLink) -> WorldState:
        self._require_active_entity(link.source_id)
        self._require_active_entity(link.target_id)
        if any(existing.id == link.id for existing in self.links):
            raise ValidationError(
                f"Die Beziehungs-ID existiert bereits: {link.id}",
                code=InvariantCode.DUPLICATE_ID,
                subject_id=link.id,
            )
        return replace(self, links=(*self.links, link))

    def remove_link(self, link_id: StableId) -> WorldState:
        if not any(link.id == link_id for link in self.links):
            raise InvalidReferenceError(
                f"Unbekannte Beziehung: {link_id}",
                code=InvariantCode.LINK_UNKNOWN,
                subject_id=link_id,
            )
        return replace(
            self, links=tuple(link for link in self.links if link.id != link_id)
        )

    def add_fact(self, fact: Fact) -> WorldState:
        if fact.subject_id is not None:
            self._require_active_entity(fact.subject_id)
        if any(existing.id == fact.id for existing in self.facts):
            raise ValidationError(
                f"Die Fakten-ID existiert bereits: {fact.id}",
                code=InvariantCode.DUPLICATE_ID,
                subject_id=fact.id,
            )
        return replace(self, facts=(*self.facts, fact))

    def remove_fact(self, fact_id: StableId) -> WorldState:
        """Retire a statement, together with the knowledge about it.

        An actor cannot keep knowing a fact the world no longer holds, so the
        matching knowledge entries go with it rather than dangling.
        """
        if not any(fact.id == fact_id for fact in self.facts):
            raise InvalidReferenceError(
                f"Unbekannte Tatsache: {fact_id}",
                code=InvariantCode.FACT_UNKNOWN,
                subject_id=fact_id,
            )
        return replace(
            self,
            facts=tuple(fact for fact in self.facts if fact.id != fact_id),
            knowledge=tuple(
                entry for entry in self.knowledge if entry.fact_id != fact_id
            ),
        )

    def set_scene_locations(self, location_ids: tuple[StableId, ...]) -> WorldState:
        """Point the narration at other locations, or at none at all."""
        inactive = {item.id for item in self.entities if item.inactive_at is not None}
        for location_id in location_ids:
            if location_id in inactive:
                raise ValidationError(
                    "Ein Schauplatz der Szene muss aktiv sein",
                    code=InvariantCode.SCENE_LOCATION_INACTIVE,
                    subject_id=location_id,
                )
        return replace(self, scene_location_ids=location_ids)

    def add_knowledge(self, entry: KnowledgeEntry) -> WorldState:
        self._require_active_fact(entry.fact_id)
        self._require_active_entity(entry.actor_id)
        # A forgotten entry is replaced; the order says who knew the fact first.
        kept = tuple(
            known
            for known in self.knowledge
            if known.forgotten_at is None
            or (known.actor_id, known.fact_id) != (entry.actor_id, entry.fact_id)
        )
        return replace(self, knowledge=(*kept, entry))

    def forget_knowledge(
        self, actor_id: StableId, fact_id: StableId, at: StorySequence
    ) -> WorldState:
        for index, entry in enumerate(self.knowledge):
            if (
                entry.actor_id == actor_id
                and entry.fact_id == fact_id
                and entry.forgotten_at is None
            ):
                break
        else:
            raise ValidationError(
                f"Die Figur kennt die Tatsache nicht: {fact_id}",
                code=InvariantCode.KNOWLEDGE_NOT_KNOWN,
                subject_id=fact_id,
            )
        return replace(
            self,
            knowledge=(
                *self.knowledge[:index],
                replace(entry, forgotten_at=at),
                *self.knowledge[index + 1 :],
            ),
        )

    def inventory(self, owner_id: StableId) -> tuple[WorldEntity, ...]:
        owner = self.entity(owner_id)
        if not owner.is_actor:
            raise ValidationError("Nur Akteure können ein Inventar besitzen")
        item_ids = {
            link.target_id
            for link in self.links
            if link.kind is RelationKind.POSSESSES and link.source_id == owner_id
        }
        return tuple(
            entity
            for entity in self.entities
            if entity.id in item_ids and entity.inactive_at is None
        )

    def location_of(self, entity_id: StableId) -> StableId | None:
        self.entity(entity_id)
        for link in self.links:
            if link.kind is RelationKind.LOCATED_IN and link.source_id == entity_id:
                return link.target_id
        return None

    def apply_operation(self, operation: StateOperation) -> WorldState:
        """Apply one approved world operation and return the new world."""
        # Imported here: ``changes`` imports this module for its value types.
        from .changes import (
            AddFact,
            AddGoal,
            AddLink,
            CreateEntity,
            DeactivateEntity,
            DeactivateFact,
            EditCharacter,
            ForgetKnowledge,
            GrantKnowledge,
            ReactivateEntity,
            ReactivateFact,
            RemoveFact,
            RemoveLink,
            SetFactVisibility,
            SetSceneLocations,
            UpdateEntity,
            UpdateGoal,
        )

        if isinstance(operation, CreateEntity):
            return self.add_entity(operation.entity)
        if isinstance(operation, UpdateEntity):
            return self.update_entity(operation.entity)
        if isinstance(operation, EditCharacter):
            return self.edit_character(operation)
        if isinstance(operation, AddLink):
            return self.add_link(operation.link)
        if isinstance(operation, RemoveLink):
            return self.remove_link(operation.link_id)
        if isinstance(operation, AddFact):
            return self.add_fact(operation.fact)
        if isinstance(operation, RemoveFact):
            return self.remove_fact(operation.fact_id)
        if isinstance(operation, DeactivateFact):
            return self.deactivate_fact(operation.fact_id, operation.inactive_at)
        if isinstance(operation, ReactivateFact):
            return self.reactivate_fact(operation.fact_id, operation.active_since)
        if isinstance(operation, DeactivateEntity):
            return self.deactivate_entity(
                operation.entity_id, operation.inactive_at, operation.reason
            )
        if isinstance(operation, ReactivateEntity):
            return self.reactivate_entity(operation.entity_id, operation.active_since)
        if isinstance(operation, SetSceneLocations):
            return self.set_scene_locations(operation.location_ids)
        if isinstance(operation, SetFactVisibility):
            return self.set_fact_visibility(operation.fact_id, operation.visibility)
        if isinstance(operation, GrantKnowledge):
            return self.add_knowledge(operation.entry)
        if isinstance(operation, ForgetKnowledge):
            return self.forget_knowledge(
                operation.actor_id, operation.fact_id, operation.at
            )
        if isinstance(operation, AddGoal):
            return self.add_goal(operation.goal)
        if isinstance(operation, UpdateGoal):
            return self.update_goal(operation.goal)
        raise ChangeRejectedError(f"Nicht unterstützte Zustandsoperation: {operation!r}")
