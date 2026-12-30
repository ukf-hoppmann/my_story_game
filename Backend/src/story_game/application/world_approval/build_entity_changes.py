"""Turn the entity items of a proposal into operations (part of step 2).

Conditions are added and ended one by one (``ApplyConditionChanges``) and the
description of an existing entity never changes; its label only changes when
``NameCharacters`` gave it its proper name, which is settled then. A profile only fills the empty
fields of a character (``FillCharacterProfile``), also when a redirected
duplicate brings it; a description proposed for a character is not stored.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Mapping

from story_game.application.diagnostics import CleanCause
from story_game.application.llm import (
    CandidateCondition,
    CandidateEntity,
    CandidateEntityUpdate,
    CandidateProfile,
    TurnChangeCandidate,
)
from story_game.application.world_approval.apply_condition_changes import (
    ApplyConditionChanges,
    ApplyConditionChangesRequest,
    ChangedConditions,
)
from story_game.application.world_approval.approval_data import ItemKey
from story_game.application.world_approval.built_items import BuiltItems
from story_game.application.world_approval.fill_character_profile import (
    FillCharacterProfile,
    FillCharacterProfileRequest,
)
from story_game.application.world_approval.redirect_duplicate_entities import (
    RedirectedEntities,
)
from story_game.application.world_approval.references import UnknownReference
from story_game.application.world_approval.report_cleaned_items import CleanedItem
from story_game.domain import (
    ActorProfile,
    ActorRole,
    CharacterProfile,
    Condition,
    CreateEntity,
    DomainError,
    EntityKind,
    InvariantCode,
    StableId,
    StateOperation,
    StorySequence,
    UpdateEntity,
    WorldEntity,
    WorldState,
)


class BuildEntityChanges:
    """What redirects add, the new entities and the updates of existing ones."""

    def __init__(
        self,
        condition_changes: ApplyConditionChanges,
        fill_profile: FillCharacterProfile,
    ) -> None:
        self._condition_changes = condition_changes
        self._fill_profile = fill_profile

    def redirect_updates(
        self,
        world: WorldState,
        redirected: RedirectedEntities,
        profiles: Mapping[StableId, list[CandidateProfile]],
        labels: Mapping[StableId, str],
    ) -> tuple[StateOperation, ...]:
        """What redirects add to existing entities (aliases with the name they
        go with, empty profile fields), kept even if every other update falls."""
        updates: list[StateOperation] = []
        for entity in world.entities:
            changed = entity
            if entity.id in redirected.gained:
                changed = replace(
                    _with_name(changed, labels), aliases=redirected.aliases[entity.id]
                )
            if entity.kind is EntityKind.CHARACTER:
                changed = replace(
                    changed,
                    profile=self._filled(changed.profile, profiles.get(entity.id, ())),
                )
            if changed != entity:
                updates.append(UpdateEntity(changed))
        return tuple(updates)

    def new_entities(
        self,
        built: BuiltItems,
        candidate: TurnChangeCandidate,
        aliases: Mapping[StableId, tuple[str, ...]],
        profiles: Mapping[StableId, list[CandidateProfile]],
        since: StorySequence,
    ) -> None:
        entities = built.references.entities
        for index, item in enumerate(candidate.new_entities):
            key = ("new_entities", index)
            if key in built.drops:
                continue
            changed = self._changed_conditions(built, key, (), item.conditions)
            is_character = item.kind is EntityKind.CHARACTER
            if is_character and item.description:
                built.cleaned.append(
                    CleanedItem(key, CleanCause.CHARACTER_DESCRIPTION, (item.description,))
                )
            profile = self._changed_profile(
                built, key, item.kind, CharacterProfile(), item.profile
            )
            if is_character:
                profile = self._filled(
                    profile, profiles.get(entities[item.local_ref], ())
                )

            def create(
                item: CandidateEntity = item,
                is_character: bool = is_character,
                conditions: tuple[Condition, ...] = changed.conditions,
                profile: CharacterProfile = profile,
            ) -> StateOperation:
                entity_id = entities[item.local_ref]
                return CreateEntity(
                    WorldEntity(
                        id=entity_id,
                        kind=item.kind,
                        label=item.label,
                        description="" if is_character else item.description,
                        actor=ActorProfile(ActorRole.NEUTRAL) if is_character else None,
                        conditions=conditions,
                        aliases=aliases.get(entity_id, item.aliases),
                        profile=profile,
                        active_since=since,
                    )
                )

            built.item(key, create, item.evidence, unknown=InvariantCode.ENTITY_UNKNOWN)

    def entity_updates(
        self,
        built: BuiltItems,
        world: WorldState,
        candidate: TurnChangeCandidate,
        aliases: Mapping[StableId, tuple[str, ...]],
        labels: Mapping[StableId, str],
    ) -> None:
        updated: dict[StableId, WorldEntity] = {}
        for index, item in enumerate(candidate.entity_updates):
            key = ("entity_updates", index)

            def update(
                item: CandidateEntityUpdate = item, key: ItemKey = key
            ) -> StateOperation | None:
                entity_id = built.references.entity(item.handle)
                try:
                    stored = world.entity(entity_id)
                except DomainError as error:
                    raise UnknownReference(str(error)) from error
                # Several updates of one entity build on each other.
                current = updated.get(entity_id, stored)
                named = _with_name(current, labels)
                changed = self._changed_conditions(
                    built, key, current.conditions,
                    item.new_conditions, item.ended_conditions,
                )
                entity = replace(
                    named,
                    conditions=changed.conditions,
                    aliases=aliases.get(entity_id, current.aliases),
                    profile=self._changed_profile(
                        built, key, current.kind, named.profile, item.profile
                    ),
                )
                if entity == current:
                    return None
                updated[entity_id] = entity
                return UpdateEntity(entity)

            built.item(key, update, item.evidence, unknown=InvariantCode.ENTITY_UNKNOWN)

    def _filled(
        self, profile: CharacterProfile, proposed: list[CandidateProfile] | tuple[()]
    ) -> CharacterProfile:
        """``profile`` with its empty fields filled; a dropped duplicate is not
        also reported as cleaned."""
        for item in proposed:
            profile = self._fill_profile.apply(
                FillCharacterProfileRequest(profile, item)
            ).data.profile
        return profile

    def _changed_conditions(
        self,
        built: BuiltItems,
        key: ItemKey,
        current: tuple[Condition, ...],
        new: tuple[CandidateCondition, ...],
        ended: tuple[str, ...] = (),
    ) -> ChangedConditions:
        """The conditions after one item; what it leaves out is remembered."""
        changed = self._condition_changes.apply(
            ApplyConditionChangesRequest(current, new, ended)
        ).data
        built.cleaned.append(
            CleanedItem(key, CleanCause.MOMENTARY_CONDITION, changed.momentary)
        )
        built.cleaned.append(
            CleanedItem(key, CleanCause.UNKNOWN_CONDITION, changed.unknown)
        )
        return changed

    def _changed_profile(
        self,
        built: BuiltItems,
        key: ItemKey,
        kind: EntityKind,
        current: CharacterProfile,
        proposed: CandidateProfile | None,
    ) -> CharacterProfile:
        """The profile after one item; what it leaves out is remembered."""
        if proposed is None:
            return current
        filled = self._fill_profile.apply(
            FillCharacterProfileRequest(current, proposed)
        ).data
        if kind is not EntityKind.CHARACTER:
            texts = (*filled.profile.filled().values(), *filled.unusable)
            built.cleaned.append(CleanedItem(key, CleanCause.UNUSABLE_PROFILE_TEXT, texts))
            return current
        built.cleaned.append(
            CleanedItem(key, CleanCause.UNUSABLE_PROFILE_TEXT, filled.unusable)
        )
        built.cleaned.append(
            CleanedItem(key, CleanCause.PROFILE_ALREADY_FILLED, filled.already_filled)
        )
        return filled.profile


def _with_name(entity: WorldEntity, labels: Mapping[StableId, str]) -> WorldEntity:
    """``entity`` under the name this turn gives it, which is settled then."""
    label = labels.get(entity.id, entity.label)
    if label == entity.label:
        return entity
    return replace(entity, label=label, profile=replace(entity.profile, name_settled=True))


__all__ = ["BuildEntityChanges"]
