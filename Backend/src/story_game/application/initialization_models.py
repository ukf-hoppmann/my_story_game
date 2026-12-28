"""Application values shared by the transient story-initialization stages."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.domain import (
    MAX_GOAL_STAGE_TARGET,
    MAX_GOAL_STAGES,
    CharacterProfile,
    StoryState,
    WorldState,
)


@dataclass(frozen=True, slots=True)
class ControllableCharacterSeed:
    """Caller-owned controllable-character identity before a WorldEntity exists."""

    name: str
    description: str = ""
    profile: CharacterProfile = CharacterProfile()

    def __post_init__(self) -> None:
        name = self.name.strip()
        if not name:
            raise ValueError("Der Name der steuerbaren Figur darf nicht leer sein")
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "description", self.description.strip())


MAIN_QUEST_TITLE_MAX_LENGTH = 120
MAIN_QUEST_DESCRIPTION_MAX_LENGTH = 1000
MAIN_QUEST_STAGE_TEXT_MAX_LENGTH = 200
"""The longest texts a user may confirm or start a main quest with."""


def _usable_stages(
    stages: tuple[ProposedStage, ...], title: str
) -> tuple[ProposedStage, ...]:
    """Unusable parts never cost the quest (llm-integration §6d)."""
    usable = tuple(
        ProposedStage(
            stage.text.strip(), min(max(stage.target, 1), MAX_GOAL_STAGE_TARGET)
        )
        for stage in stages
        if stage.text.strip()
    )[:MAX_GOAL_STAGES]
    return usable or (ProposedStage(title),)


@dataclass(frozen=True, slots=True)
class ProposedStage:
    """A stage as proposed or edited; not yet checked."""

    text: str
    target: int = 1


@dataclass(frozen=True, slots=True)
class ProposedMainQuest:
    """A main quest the model proposes; a ``Goal`` only once the user takes it."""

    title: str
    description: str
    stages: tuple[ProposedStage, ...] = ()
    """One to three usable ones, whatever was proposed."""

    def __post_init__(self) -> None:
        for name in ("title", "description"):
            value = getattr(self, name).strip()
            if not value:
                raise ValueError(f"{name} der Hauptquest darf nicht leer sein")
            object.__setattr__(self, name, value)
        object.__setattr__(self, "stages", _usable_stages(self.stages, self.title))


@dataclass(frozen=True, slots=True)
class InitializedStory:
    """Complete transient output before GameRun persistence is allowed."""

    story_state: StoryState
    world_state: WorldState
    suggested_title: str = ""
    continuation_options: tuple[str, ...] = ()
    """Suggested next-action choices for the player, from the opening narration.

    Transient UI presentation data, never part of ``story_state`` or a
    persisted ``GameState``.
    """
    main_quest: ProposedMainQuest | None = None
