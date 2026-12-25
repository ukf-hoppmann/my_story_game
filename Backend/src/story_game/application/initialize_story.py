"""Top-level orchestration for transient story and world initialization."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.approve_initial_world import (
    ApproveInitialWorld,
    ApproveInitialWorldRequest,
)
from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.diagnostics import DiagnosticsLog, NullDiagnosticsLog
from story_game.application.initial_world_extraction import (
    ExtractInitialWorldState,
    ExtractInitialWorldStateRequest,
)
from story_game.application.initialization_errors import (
    StoryInitializationError,
    StoryInitializationStage,
)
from story_game.application.initialization_models import (
    ControllableCharacterSeed,
    InitializedStory,
)
from story_game.application.initialization_policy import validate_seed_only_world
from story_game.application.reconcile_seed_character import (
    ReconcileSeedCharacter,
    ReconcileSeedCharacterRequest,
)
from story_game.application.seed_world_state import (
    BuildSeedWorldState,
    BuildSeedWorldStateRequest,
)
from story_game.application.story_initialization import (
    GenerateInitialStoryState,
    GenerateInitialStoryStateRequest,
)
from story_game.application.world_tracking import WorldTrackingPolicy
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


class InitializeStory:
    """Run opening generation, initial extraction and its approval in order.

    The extraction only yields an untrusted candidate; ``ApproveInitialWorld``
    turns it into the world item by item, then ``ReconcileSeedCharacter`` brings
    the caller's character into it (llm-integration §6a-2). While world tracking
    is disabled (llm-integration §6c), the seed-only world replaces both.
    """

    def __init__(
        self,
        story_generation: GenerateInitialStoryState,
        world_extraction: ExtractInitialWorldState,
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
        *,
        approve_world: ApproveInitialWorld,
        seed_world: BuildSeedWorldState,
        world_tracking: WorldTrackingPolicy,
        reconcile_seed: ReconcileSeedCharacter | None = None,
    ) -> None:
        self._story_generation = story_generation
        self._world_extraction = world_extraction
        self._approve_world = approve_world
        self._diagnostics = diagnostics
        self._seed_world = seed_world
        self._world_tracking = world_tracking
        self._reconcile_seed = reconcile_seed or ReconcileSeedCharacter()

    def apply(
        self, request: InitializeStoryRequest
    ) -> OperationResult[InitializedStory, StoryInitializationError]:
        extraction_enabled = self._world_tracking.extraction_enabled()
        if not extraction_enabled:
            # Checked before the opening: otherwise a whole model call is
            # spent on a proposal that offers nobody to play.
            invalid = validate_seed_only_world(
                request.configuration,
                request.controllable_characters,
                StoryInitializationStage.STORY_GENERATION,
            )
            if invalid is not None:
                return Failure(invalid)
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
        if extraction_enabled:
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
            approved = self._approve_world.apply(
                ApproveInitialWorldRequest(extracted.data.candidate)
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
            world_state = reconciled.data
            suggested_title = extracted.data.suggested_title
        else:
            self._diagnostics.trace("initialize_story.seed_world.start")
            seeded = self._seed_world.apply(
                BuildSeedWorldStateRequest(
                    request.configuration, request.controllable_characters
                )
            )
            if isinstance(seeded, Failure):
                return seeded
            world_state = seeded.data.world_state
            suggested_title = seeded.data.suggested_title
        self._diagnostics.trace("initialize_story.done")
        return Success(
            InitializedStory(
                generated.data.story_state,
                world_state,
                suggested_title,
                generated.data.continuation_options,
            )
        )
