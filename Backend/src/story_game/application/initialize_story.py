"""Top-level orchestration for transient story and world initialization."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.world_approval.approve_initial_world import (
    ApproveInitialWorld,
    ApproveInitialWorldRequest,
    build_approve_initial_world,
)
from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.diagnostics import DiagnosticsLog, NullDiagnosticsLog
from story_game.application.initial_world_extraction import (
    ExtractInitialWorldState,
    ExtractInitialWorldStateRequest,
)
from story_game.application.initialization_errors import StoryInitializationError
from story_game.application.initialization_models import (
    ControllableCharacterSeed,
    InitializedStory,
)
from story_game.application.reconcile_seed_character import (
    ReconcileSeedCharacter,
    ReconcileSeedCharacterRequest,
)
from story_game.application.story_initialization import (
    GenerateInitialStoryState,
    GenerateInitialStoryStateRequest,
)
from story_game.domain import GameConfiguration


@dataclass(frozen=True, slots=True)
class InitializeStoryRequest:
    """All caller-owned input required before either model process starts."""

    configuration: GameConfiguration
    initial_prompt: str
    controllable_characters: tuple[ControllableCharacterSeed, ...] = ()

    def __post_init__(self) -> None:
        prompt = self.initial_prompt.strip()
        if not prompt:
            raise ValueError("Der Initialprompt darf nicht leer sein")
        object.__setattr__(self, "initial_prompt", prompt)


def build_initialize_story(
    story_generation: GenerateInitialStoryState,
    world_extraction: ExtractInitialWorldState,
    diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    *,
    approve_world: ApproveInitialWorld | None = None,
    reconcile_seed: ReconcileSeedCharacter = ReconcileSeedCharacter(),
) -> InitializeStory:
    """Wire the initialization; the approval logs to the same diagnostics."""
    return InitializeStory(
        story_generation,
        world_extraction,
        diagnostics,
        approve_world=approve_world
        or build_approve_initial_world(diagnostics=diagnostics),
        reconcile_seed=reconcile_seed,
    )


class InitializeStory:
    """Run opening generation, initial extraction and its approval in order.

    The extraction only yields an untrusted candidate; ``ApproveInitialWorld``
    turns it into the world item by item, then ``ReconcileSeedCharacter`` brings
    the caller's character into it (llm-integration §6a-2). The world-tracking
    switch does not apply here: it only affects turns (llm-integration §6c).
    """

    def __init__(
        self,
        story_generation: GenerateInitialStoryState,
        world_extraction: ExtractInitialWorldState,
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
        *,
        approve_world: ApproveInitialWorld,
        reconcile_seed: ReconcileSeedCharacter,
    ) -> None:
        self._story_generation = story_generation
        self._world_extraction = world_extraction
        self._approve_world = approve_world
        self._diagnostics = diagnostics
        self._reconcile_seed = reconcile_seed

    def apply(
        self, request: InitializeStoryRequest
    ) -> OperationResult[InitializedStory, StoryInitializationError]:
        self._diagnostics.trace("initialize_story.story_generation.start")
        generated = self._story_generation.apply(
            GenerateInitialStoryStateRequest(
                request.configuration,
                request.initial_prompt,
                request.controllable_characters,
            )
        )
        if isinstance(generated, Failure):
            return generated
        self._diagnostics.trace("initialize_story.world_extraction.start")
        extracted = self._world_extraction.apply(
            ExtractInitialWorldStateRequest(
                request.configuration,
                generated.data.story_state,
                request.controllable_characters,
            )
        )
        if isinstance(extracted, Failure):
            return extracted
        self._diagnostics.trace("initialize_story.world_approval.start")
        opening = generated.data.story_state.initialization
        approved = self._approve_world.apply(
            ApproveInitialWorldRequest(
                extracted.data.candidate,
                "" if opening is None else opening.narration,
            )
        )
        if isinstance(approved, Failure):
            return approved
        self._diagnostics.trace("initialize_story.seed_reconciliation.start")
        reconciled = self._reconcile_seed.apply(
            ReconcileSeedCharacterRequest(
                request.configuration,
                approved.data,
                request.controllable_characters,
            )
        )
        if isinstance(reconciled, Failure):
            return reconciled
        self._diagnostics.trace("initialize_story.done")
        return Success(
            InitializedStory(
                generated.data.story_state,
                reconciled.data,
                generated.data.suggested_title,
                generated.data.continuation_options,
                generated.data.main_quest,
            )
        )
