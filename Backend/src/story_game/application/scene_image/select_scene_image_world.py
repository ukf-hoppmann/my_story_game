"""Select the world-state facts one scene image is written from."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import OperationResult, Success
from story_game.application.llm import (
    SceneImageCharacterContext,
    SceneImageConditionContext,
    SceneImageItemContext,
    SceneImageLocationContext,
    SceneImageWorldContext,
    SummarizedTurn,
)
from story_game.application.profile_text import gender_text
from story_game.application.resolve_mentioned_entities import (
    ResolveMentionedEntities,
    ResolveMentionedEntitiesRequest,
)
from story_game.domain import EntityKind, StableId, WorldEntity, WorldState

from .errors import SceneImageError

_CAST_KINDS = frozenset({EntityKind.CHARACTER, EntityKind.CREATURE})
DEFAULT_MAX_CHARACTERS = 6


@dataclass(frozen=True, slots=True)
class SelectSceneImageWorldRequest:
    world: WorldState
    turns: tuple[SummarizedTurn, ...]
    """The window the image is written from, oldest first."""


def build_select_scene_image_world(
    max_characters: int = DEFAULT_MAX_CHARACTERS,
    mentions: ResolveMentionedEntities = ResolveMentionedEntities(),
) -> SelectSceneImageWorld:
    """Wire the selection with the story turn's mention matching."""
    return SelectSceneImageWorld(max_characters, mentions=mentions)


class SelectSceneImageWorld:
    """Pick the cast and the scene location for one image, without a model call.

    A character belongs to the picture when the turn texts name it (label or
    alias, the same whole-word matching the story turn uses). Characters named
    in the latest turn come first, then those only named in earlier turns of
    the window; at most ``max_characters`` are kept. Only characters and
    creatures qualify; locations, items and factions are never cast members
    (items appear only as what a character carries). The scene location is the
    world's own scene pointer. Nothing is filtered by visibility on purpose:
    the context type has no field for knowledge, goals or hidden facts.
    """

    def __init__(
        self,
        max_characters: int = DEFAULT_MAX_CHARACTERS,
        *,
        mentions: ResolveMentionedEntities,
    ) -> None:
        if max_characters < 1:
            raise ValueError("max_characters muss mindestens 1 sein")
        self._max_characters = max_characters
        self._mentions = mentions

    def apply(
        self, request: SelectSceneImageWorldRequest
    ) -> OperationResult[SceneImageWorldContext, SceneImageError]:
        world = request.world
        ranked: list[WorldEntity] = []
        seen: set[StableId] = set()
        for turn in reversed(request.turns):
            found = self._mentions.apply(
                ResolveMentionedEntitiesRequest(world, turn.player_input, turn.narration)
            )
            assert isinstance(found, Success)
            mentioned = {candidate.entity_id for candidate in found.data}
            for entity in world.active_entities:
                if entity.id in mentioned and entity.id not in seen and _in_cast(entity):
                    seen.add(entity.id)
                    ranked.append(entity)
        return Success(
            SceneImageWorldContext(
                location=_location(world),
                characters=tuple(
                    _character(world, entity) for entity in ranked[: self._max_characters]
                ),
            )
        )


def _in_cast(entity: WorldEntity) -> bool:
    return entity.kind in _CAST_KINDS


def _location(world: WorldState) -> SceneImageLocationContext | None:
    location_id = world.primary_scene_location()
    if location_id is None:
        return None
    location = world.entity(location_id)
    return SceneImageLocationContext(location.label, location.description)


def _character(world: WorldState, entity: WorldEntity) -> SceneImageCharacterContext:
    return SceneImageCharacterContext(
        label=entity.label,
        description=entity.description,
        conditions=tuple(
            SceneImageConditionContext(condition.name, condition.description)
            for condition in entity.conditions
        ),
        items=tuple(
            SceneImageItemContext(item.label, item.description)
            for item in (world.inventory(entity.id) if entity.is_actor else ())
        ),
        age=entity.profile.age,
        gender=gender_text(entity.profile.gender),
        appearance=entity.profile.appearance,
    )


__all__ = [
    "DEFAULT_MAX_CHARACTERS",
    "SelectSceneImageWorld",
    "SelectSceneImageWorldRequest",
    "build_select_scene_image_world",
]
