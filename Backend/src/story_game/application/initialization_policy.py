"""Validate caller-controlled initialization choices before model invocation."""

from __future__ import annotations

from collections.abc import Sequence

from story_game.domain import EntityKind, GameConfiguration, WorldEntity

from .initialization_errors import (
    StoryInitializationError,
    StoryInitializationErrorKind,
    StoryInitializationStage,
)
from .initialization_models import ControllableCharacterSeed

_NARRATOR_PERSPECTIVES = {"first_person", "second_person"}
_NARRATOR_LABELS = {"ich", "du", "i", "you", "me"}


def seed_reconciliation_applies(
    configuration: GameConfiguration,
    controllable_characters: tuple[ControllableCharacterSeed, ...],
) -> bool:
    """Whether the caller's seed is reconciled with the world (llm-integration §6a-2)."""
    return (
        configuration.prompt_profile.control_mode == "player"
        and len(controllable_characters) == 1
    )


def player_character_is_open(
    configuration: GameConfiguration,
    controllable_characters: tuple[ControllableCharacterSeed, ...],
) -> bool:
    """Whether the main character has to come from the premise (§5a)."""
    return (
        configuration.prompt_profile.control_mode == "player"
        and not controllable_characters
    )


def index_of_narrator(
    entities: Sequence[WorldEntity], perspective: str
) -> int | None:
    """The character the model named only by a narrator pronoun, if any."""
    if perspective not in _NARRATOR_PERSPECTIVES:
        return None
    for index, entity in enumerate(entities):
        if (
            entity.kind is EntityKind.CHARACTER
            and entity.label.casefold() in _NARRATOR_LABELS
        ):
            return index
    return None


def validate_seed_only_world(
    configuration: GameConfiguration,
    controllable_characters: tuple[ControllableCharacterSeed, ...],
    stage: StoryInitializationStage,
) -> StoryInitializationError | None:
    """Without Extraction (§6c) nobody but the seed could become the player."""
    if player_character_is_open(configuration, controllable_characters):
        return StoryInitializationError(
            StoryInitializationErrorKind.MISSING_PLAYER_CHARACTER,
            stage,
            "Die Weltverfolgung ist ausgeschaltet. Gib deiner Figur deshalb "
            "im Schritt „Figur“ einen Namen.",
        )
    return None


def validate_initialization_choices(
    configuration: GameConfiguration,
    controllable_characters: tuple[ControllableCharacterSeed, ...],
    stage: StoryInitializationStage,
) -> StoryInitializationError | None:
    profile = configuration.prompt_profile
    control_mode = profile.control_mode
    perspective = profile.perspective

    if control_mode not in {"player", "director"}:
        return StoryInitializationError(
            StoryInitializationErrorKind.INVALID_CONFIGURATION,
            stage,
            f"Unbekannter Control Mode: {control_mode}",
        )
    if perspective in _NARRATOR_PERSPECTIVES and control_mode == "director":
        return StoryInitializationError(
            StoryInitializationErrorKind.INVALID_CONFIGURATION,
            stage,
            "First und Second Person sind im Director Mode nicht erlaubt.",
        )
    if control_mode == "player" and len(controllable_characters) > 1:
        return StoryInitializationError(
            StoryInitializationErrorKind.MISSING_PLAYER_CHARACTER,
            stage,
            "Der Player Mode erlaubt höchstens einen vom User angelegten Charakter.",
        )
    names = [seed.name.casefold() for seed in controllable_characters]
    if len(names) != len(set(names)):
        return StoryInitializationError(
            StoryInitializationErrorKind.DUPLICATE_CONTROLLABLE_CHARACTER,
            stage,
            "Steuerbare Figuren müssen sich im Namen unterscheiden.",
        )
    return None
