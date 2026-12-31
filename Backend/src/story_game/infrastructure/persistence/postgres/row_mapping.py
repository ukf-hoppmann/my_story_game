"""Conversions between Domain values and PostgreSQL rows."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from uuid import UUID

from psycopg.types.json import Jsonb

from story_game.application.profile_text import gender_text
from story_game.domain import (
    PROFILE_TEXT_FIELDS,
    ActorProfile,
    ActorRole,
    CharacterProfile,
    Condition,
    EntityKind,
    InactiveReason,
    EntityLink,
    Fact,
    FactLifetime,
    GameConfiguration,
    Gender,
    Goal,
    GoalKind,
    GoalStage,
    GoalStageEntry,
    GoalStatus,
    KnowledgeEntry,
    PromptProfile,
    RelationKind,
    StableId,
    StorySequence,
    Visibility,
    VisibilityScope,
    WorldEntity,
    WorldRule,
)
from story_game.infrastructure.persistence.errors import PersistenceConsistencyError


def jsonb(value: Any) -> Jsonb:
    return Jsonb(value)


def configuration_values(configuration: GameConfiguration) -> dict[str, Any]:
    return {
        "language": configuration.language,
        "genre": configuration.prompt_profile.genre,
        "tone": configuration.prompt_profile.tone,
        "prose_style": configuration.prompt_profile.prose_style,
        "perspective": configuration.prompt_profile.perspective,
        "pacing": configuration.prompt_profile.pacing,
        "length": configuration.prompt_profile.length,
        "control_mode": configuration.prompt_profile.control_mode,
        "player_agency": configuration.prompt_profile.player_agency,
        "consequence": configuration.prompt_profile.consequence,
        "challenge": configuration.prompt_profile.challenge,
        "content_profile": configuration.prompt_profile.content_profile,
        "narrative_boundaries": jsonb(list(configuration.narrative_boundaries)),
        "prompt_package_id": configuration.prompt_package_id,
        "prompt_package_version": configuration.prompt_package_version,
        "quests_enabled": configuration.quests_enabled,
    }


def configuration_from_row(row: Mapping[str, Any]) -> GameConfiguration:
    return GameConfiguration(
        language=_text(row, "language"),
        prompt_profile=PromptProfile(
            genre=_text(row, "genre"),
            tone=_optional_text(row, "tone"),
            prose_style=_text(row, "prose_style"),
            perspective=_text(row, "perspective"),
            pacing=_text(row, "pacing"),
            length=_text(row, "length"),
            control_mode=_text(row, "control_mode"),
            player_agency=_text(row, "player_agency"),
            consequence=_text(row, "consequence"),
            challenge=_text(row, "challenge"),
            content_profile=_text(row, "content_profile"),
        ),
        narrative_boundaries=tuple(
            _value_text(item, "narrative boundary")
            for item in _json_list(row.get("narrative_boundaries"), "narrative_boundaries")
        ),
        prompt_package_id=_text(row, "prompt_package_id"),
        prompt_package_version=_text(row, "prompt_package_version"),
        quests_enabled=bool(row["quests_enabled"]),
    )


def visibility_values(visibility: Visibility) -> dict[str, str | UUID | None]:
    return {
        "visibility_scope": visibility.scope.value,
        "visibility_actor_id": (
            None if visibility.actor_id is None else visibility.actor_id.value
        ),
    }


def visibility_from_row(row: Mapping[str, Any]) -> Visibility:
    actor_id = row.get("visibility_actor_id")
    return Visibility(
        VisibilityScope(_text(row, "visibility_scope")),
        (
            None
            if actor_id is None
            else stable_id_from_row(row, "visibility_actor_id")
        ),
    )


def entity_values(
    run_id: StableId, revision: int, position: int, entity: WorldEntity
) -> dict[str, Any]:
    return {
        "run_id": run_id.value,
        "revision": revision,
        "position": position,
        "entity_id": entity.id.value,
        "kind": entity.kind.value,
        "label": entity.label,
        "description": entity.description,
        "actor_role": None if entity.actor is None else entity.actor.role.value,
        "conditions": jsonb(
            [
                {"name": condition.name, "description": condition.description}
                for condition in entity.conditions
            ]
        ),
        "aliases": jsonb(list(entity.aliases)),
        "inactive_at": _sequence_value(entity.inactive_at),
        "profile": jsonb(_profile_values(entity.profile)),
        "active_since": _sequence_value(entity.active_since),
        "inactive_reason": (
            None if entity.inactive_reason is None else entity.inactive_reason.value
        ),
    }


def _profile_values(profile: CharacterProfile) -> dict[str, Any]:
    """Only what is filled, so an empty profile is ``{}`` like an old row."""
    values: dict[str, Any] = dict(profile.filled())
    if profile.edited_by_user:
        values["edited_by_user"] = True
    if profile.name_settled:
        values["name_settled"] = True
    return values


_STORED_GENDERS = {gender.value: gender for gender in Gender} | {
    gender_text(gender): gender for gender in Gender
}
"""Before the gender was a choice, rows held free text. The German words of the
choice still count; any other text ("er") reads as not known."""


def _profile_from_row(row: Mapping[str, Any]) -> CharacterProfile:
    values = row.get("profile") or {}
    return CharacterProfile(
        gender=_STORED_GENDERS.get(str(values.get("gender") or "").casefold()),
        **{name: str(values.get(name) or "") for name in PROFILE_TEXT_FIELDS},
        edited_by_user=bool(values.get("edited_by_user")),
        name_settled=bool(values.get("name_settled")),
    )


def entity_from_row(row: Mapping[str, Any]) -> WorldEntity:
    actor_role = row.get("actor_role")
    reason = row.get("inactive_reason")
    return WorldEntity(
        stable_id_from_row(row, "entity_id"),
        EntityKind(_text(row, "kind")),
        _text(row, "label"),
        str(row.get("description") or ""),
        None if actor_role is None else ActorProfile(ActorRole(str(actor_role))),
        tuple(
            Condition(
                _json_text(item, "name"),
                _json_text(item, "description", default=""),
            )
            for item in _json_list(row.get("conditions"), "conditions")
        ),
        tuple(
            _value_text(item, "alias")
            for item in _json_list(row.get("aliases"), "aliases")
        ),
        _optional_sequence(row),
        _profile_from_row(row),
        _optional_sequence(row, "active_since"),
        None if reason is None else InactiveReason(str(reason)),
    )


def link_values(
    run_id: StableId, revision: int, position: int, link: EntityLink
) -> dict[str, Any]:
    return {
        "run_id": run_id.value,
        "revision": revision,
        "position": position,
        "link_id": link.id.value,
        "source_id": link.source_id.value,
        "target_id": link.target_id.value,
        "kind": link.kind.value,
        **visibility_values(link.visibility),
        "quantity": link.quantity,
        "description": link.description,
    }


def link_from_row(row: Mapping[str, Any]) -> EntityLink:
    quantity = row.get("quantity")
    return EntityLink(
        stable_id_from_row(row, "link_id"),
        stable_id_from_row(row, "source_id"),
        stable_id_from_row(row, "target_id"),
        RelationKind(_text(row, "kind")),
        visibility_from_row(row),
        None if quantity is None else int(quantity),
        str(row.get("description") or ""),
    )


def fact_values(
    run_id: StableId, revision: int, position: int, fact: Fact
) -> dict[str, Any]:
    return {
        "run_id": run_id.value,
        "revision": revision,
        "position": position,
        "fact_id": fact.id.value,
        "statement": fact.statement,
        "subject_id": None if fact.subject_id is None else fact.subject_id.value,
        **visibility_values(fact.visibility),
        "inactive_at": _sequence_value(fact.inactive_at),
        "lifetime": fact.lifetime.value,
        "active_since": _sequence_value(fact.active_since),
    }


def fact_from_row(row: Mapping[str, Any]) -> Fact:
    subject_id = row.get("subject_id")
    return Fact(
        id=stable_id_from_row(row, "fact_id"),
        statement=_text(row, "statement"),
        visibility=visibility_from_row(row),
        subject_id=(
            None if subject_id is None else stable_id_from_row(row, "subject_id")
        ),
        inactive_at=_optional_sequence(row),
        lifetime=FactLifetime(_text(row, "lifetime")),
        active_since=_optional_sequence(row, "active_since"),
    )


def knowledge_values(
    run_id: StableId, revision: int, position: int, entry: KnowledgeEntry
) -> dict[str, Any]:
    return {
        "run_id": run_id.value,
        "revision": revision,
        "position": position,
        "actor_id": entry.actor_id.value,
        "fact_id": entry.fact_id.value,
        "learned_at": entry.learned_at.value,
        "forgotten_at": None if entry.forgotten_at is None else entry.forgotten_at.value,
    }


def knowledge_from_row(row: Mapping[str, Any]) -> KnowledgeEntry:
    forgotten_at = row.get("forgotten_at")
    return KnowledgeEntry(
        stable_id_from_row(row, "actor_id"),
        stable_id_from_row(row, "fact_id"),
        StorySequence(int(row["learned_at"])),
        None if forgotten_at is None else StorySequence(int(forgotten_at)),
    )


def rule_values(
    run_id: StableId, revision: int, position: int, rule: WorldRule
) -> dict[str, Any]:
    return {
        "run_id": run_id.value,
        "revision": revision,
        "position": position,
        "rule_id": rule.id.value,
        "statement": rule.statement,
        **visibility_values(rule.visibility),
    }


def rule_from_row(row: Mapping[str, Any]) -> WorldRule:
    return WorldRule(
        id=stable_id_from_row(row, "rule_id"),
        statement=_text(row, "statement"),
        visibility=visibility_from_row(row),
    )


def goal_values(
    run_id: StableId, revision: int, position: int, goal: Goal
) -> dict[str, Any]:
    return {
        "run_id": run_id.value,
        "revision": revision,
        "position": position,
        "goal_id": goal.id.value,
        "kind": goal.kind.value,
        "title": goal.title,
        "description": goal.description,
        "status": goal.status.value,
        "started_at": _sequence_value(goal.started_at),
        "ended_at": _sequence_value(goal.ended_at),
    }


def goal_stage_entry_from_row(row: Mapping[str, Any]) -> GoalStageEntry:
    return GoalStageEntry(
        _text(row, "name"), StorySequence(int(row["counted_at"]))
    )


def goal_stage_from_row(
    row: Mapping[str, Any], entries: tuple[GoalStageEntry, ...]
) -> GoalStage:
    return GoalStage(_text(row, "text"), int(row["target"]), entries)


def goal_from_row(
    row: Mapping[str, Any],
    owner_entity_ids: tuple[StableId, ...],
    stages: tuple[GoalStage, ...],
) -> Goal:
    return Goal(
        stable_id_from_row(row, "goal_id"),
        GoalKind(_text(row, "kind")),
        _text(row, "title"),
        _text(row, "description"),
        GoalStatus(_text(row, "status")),
        owner_entity_ids,
        _optional_sequence(row, "started_at"),
        _optional_sequence(row, "ended_at"),
        stages,
    )


def _sequence_value(sequence: StorySequence | None) -> int | None:
    return None if sequence is None else sequence.value


def _optional_sequence(
    row: Mapping[str, Any], column: str = "inactive_at"
) -> StorySequence | None:
    value = row.get(column)
    return None if value is None else StorySequence(int(value))


def stable_id_from_row(row: Mapping[str, Any], key: str) -> StableId:
    value = row.get(key)
    if not isinstance(value, UUID):
        raise PersistenceConsistencyError(f"Die Datenbankspalte {key} ist keine UUID")
    return StableId(value)


def _text(row: Mapping[str, Any], key: str) -> str:
    value = row.get(key)
    if not isinstance(value, str) or not value.strip():
        raise PersistenceConsistencyError(f"Die Datenbankspalte {key} ist ungültig")
    return value


def _optional_text(row: Mapping[str, Any], key: str) -> str | None:
    value = row.get(key)
    if value is None:
        return None
    return _text(row, key)


def _json_list(value: Any, key: str) -> list[Any]:
    if not isinstance(value, list):
        raise PersistenceConsistencyError(f"Das JSON-Feld {key} muss eine Liste sein")
    return value


def _json_text(
    value: Mapping[str, Any], key: str, *, default: str | None = None
) -> str:
    item = value.get(key, default)
    if not isinstance(item, str):
        raise PersistenceConsistencyError(f"Das JSON-Feld {key} muss Text sein")
    return item


def _value_text(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PersistenceConsistencyError(f"{label} muss Text sein")
    return value
