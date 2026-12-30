"""Bring the caller's character into the approved initial world (§6a-2)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.initialization_errors import (
    StoryInitializationError,
    StoryInitializationErrorKind,
    StoryInitializationStage,
)
from story_game.application.initialization_models import ControllableCharacterSeed
from story_game.application.initialization_policy import (
    index_of_narrator,
    seed_reconciliation_applies,
)
from story_game.domain import (
    ActorProfile,
    ActorRole,
    DomainError,
    EntityKind,
    GameConfiguration,
    StableId,
    StorySequence,
    WorldEntity,
    WorldState,
)


@dataclass(frozen=True, slots=True)
class ReconcileSeedCharacterRequest:
    configuration: GameConfiguration
    world: WorldState
    controllable_characters: tuple[ControllableCharacterSeed, ...]


class ReconcileSeedCharacter:
    """Make sure the caller's character exists in the world under its own name.

    Deterministic, no model call. The model often names a first- or
    second-person narrator only by pronoun, so the seed is matched by name or
    alias, else merged into a narrator-pronoun character, else added. What the
    seed says about the character wins; its empty profile fields keep the
    extracted text. The name of the seed is settled, so no turn changes it. The
    character keeps the neutral role; the player role is a confirmation decision.
    """

    def __init__(self, new_id: Callable[[], StableId] = StableId.new) -> None:
        self._new_id = new_id

    def apply(
        self, request: ReconcileSeedCharacterRequest
    ) -> OperationResult[WorldState, StoryInitializationError]:
        world = request.world
        if not seed_reconciliation_applies(
            request.configuration, request.controllable_characters
        ):
            return Success(world)
        seed = request.controllable_characters[0]
        perspective = request.configuration.prompt_profile.perspective
        entities = list(world.entities)
        try:
            index = _index_of_named(entities, seed.name)
            if index is not None:
                entities[index] = _named_match(entities[index], seed)
            else:
                index = index_of_narrator(entities, perspective)
                if index is not None:
                    entities[index] = _merged_narrator(entities[index], seed)
                else:
                    entities.append(
                        WorldEntity(
                            id=self._new_id(),
                            kind=EntityKind.CHARACTER,
                            label=seed.name,
                            description=seed.description,
                            actor=ActorProfile(ActorRole.NEUTRAL),
                            profile=replace(seed.profile, name_settled=True),
                            active_since=StorySequence(1),
                        )
                    )
            return Success(replace(world, entities=tuple(entities)))
        except DomainError as error:
            return Failure(
                StoryInitializationError(
                    StoryInitializationErrorKind.DOMAIN_REJECTION,
                    StoryInitializationStage.WORLD_EXTRACTION,
                    str(error),
                )
            )


def _index_of_named(entities: list[WorldEntity], name: str) -> int | None:
    wanted = name.casefold()
    for index, entity in enumerate(entities):
        if entity.kind is not EntityKind.CHARACTER:
            continue
        if wanted in {entity.label.casefold(), *(a.casefold() for a in entity.aliases)}:
            return index
    return None


def _named_match(entity: WorldEntity, seed: ControllableCharacterSeed) -> WorldEntity:
    return replace(
        entity,
        description=seed.description or entity.description,
        actor=entity.actor or ActorProfile(ActorRole.NEUTRAL),
        profile=replace(
            seed.profile.filled_from(entity.profile),
            name_settled=entity.label.casefold() == seed.name.casefold(),
        ),
    )


def _merged_narrator(entity: WorldEntity, seed: ControllableCharacterSeed) -> WorldEntity:
    aliases = entity.aliases
    if entity.label not in aliases:
        aliases = (*aliases, entity.label)
    return replace(
        entity,
        label=seed.name,
        description=seed.description or entity.description,
        aliases=aliases,
        actor=entity.actor or ActorProfile(ActorRole.NEUTRAL),
        profile=replace(seed.profile.filled_from(entity.profile), name_settled=True),
    )


__all__ = ["ReconcileSeedCharacter", "ReconcileSeedCharacterRequest"]
