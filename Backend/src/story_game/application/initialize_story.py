"""Top-level orchestration for transient story and world initialization."""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial

from story_game.application.world_approval.approve_initial_world import (
    ApproveInitialWorld,
    ApproveInitialWorldRequest,
    build_approve_initial_world,
)
from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.diagnostics import (
    DiagnosticsLog,
    MainQuestCallFailed,
    NullDiagnosticsLog,
)
from story_game.application.extract_story_turn_changes import (
    ExtractStoryTurnChanges,
    ExtractStoryTurnChangesRequest,
)
from story_game.application.initialization_errors import (
    StoryInitializationError,
    StoryInitializationErrorKind,
    StoryInitializationStage,
    extraction_model_failure,
)
from story_game.application.initialization_models import (
    ControllableCharacterSeed,
    InitializedStory,
    ProposedMainQuest,
)
from story_game.application.main_quest.derive_main_quest import (
    DeriveMainQuestRequest,
)
from story_game.application.main_quest.draft_main_quest import DraftMainQuest
from story_game.application.reconcile_seed_character import (
    ReconcileSeedCharacter,
    ReconcileSeedCharacterRequest,
)
from story_game.application.story_initialization import (
    GenerateInitialStoryState,
    GenerateInitialStoryStateRequest,
)
from story_game.application.story_turn_context_errors import ContextSelectionError
from story_game.application.story_turn_errors import StoryTurnError
from story_game.application.turn_call_pool import TurnCallPool
from story_game.application.turn_schedule import TurnSchedulePolicy
from story_game.domain import GameConfiguration, WorldState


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
    extract_changes: ExtractStoryTurnChanges,
    draft_main_quest: DraftMainQuest,
    diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    *,
    turn_schedule: TurnSchedulePolicy,
    approve_world: ApproveInitialWorld | None = None,
    reconcile_seed: ReconcileSeedCharacter = ReconcileSeedCharacter(),
) -> InitializeStory:
    """Wire the initialization; the approval logs to the same diagnostics."""
    return InitializeStory(
        story_generation,
        extract_changes,
        draft_main_quest,
        diagnostics,
        turn_schedule=turn_schedule,
        approve_world=approve_world
        or build_approve_initial_world(diagnostics=diagnostics),
        reconcile_seed=reconcile_seed,
    )


class InitializeStory:
    """Run opening generation, extraction and its approval in order.

    While quests are enabled, the main quest is drafted from the prompt and the
    opening, behind the extraction in the same pool; without one the proposal
    still comes (llm-integration §6d).

    The extraction is the one of a turn, run against an empty world and split
    and limited by the same settings; it only yields an untrusted candidate.
    ``ApproveInitialWorld`` turns it into the world item by item, then
    ``ReconcileSeedCharacter`` brings the caller's character into it
    (llm-integration §6a-2). The world-tracking switch does not apply here: it
    only affects turns (llm-integration §6c).
    """

    def __init__(
        self,
        story_generation: GenerateInitialStoryState,
        extract_changes: ExtractStoryTurnChanges,
        draft_main_quest: DraftMainQuest,
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
        *,
        turn_schedule: TurnSchedulePolicy,
        approve_world: ApproveInitialWorld,
        reconcile_seed: ReconcileSeedCharacter,
    ) -> None:
        self._story_generation = story_generation
        self._extract_changes = extract_changes
        self._draft_main_quest = draft_main_quest
        self._turn_schedule = turn_schedule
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
        opening = generated.data.story_state.initialization
        assert opening is not None  # a generated opening always carries it
        self._diagnostics.trace("initialize_story.world_extraction.start")
        with TurnCallPool(self._turn_schedule.schedule().max_parallel_calls) as pool:
            quest_call = (
                pool.queue_behind(
                    partial(
                        self._draft_main_quest.apply,
                        _main_quest_request(request, opening.narration),
                    )
                )
                if request.configuration.quests_enabled
                else None
            )
            extracted = self._extract_changes.apply(
                ExtractStoryTurnChangesRequest(
                    WorldState(),
                    (),
                    request.configuration,
                    opening.narration,
                    pool=pool,
                    opening=True,
                )
            )
            if isinstance(extracted, Failure):
                return Failure(_world_extraction_failure(extracted.error))
            main_quest = (
                None
                if quest_call is None
                else self._proposed(pool.result_of(quest_call))
            )
        self._diagnostics.trace("initialize_story.world_approval.start")
        approved = self._approve_world.apply(
            ApproveInitialWorldRequest(extracted.data.candidate, opening.narration)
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
                main_quest,
            )
        )

    def _proposed(
        self, drafted: OperationResult[ProposedMainQuest, StoryTurnError]
    ) -> ProposedMainQuest | None:
        if isinstance(drafted, Failure):
            self._diagnostics.record(
                MainQuestCallFailed(
                    call="main_quest_next", error_kind=drafted.error.kind.value
                )
            )
            return None
        return drafted.data


def _main_quest_request(
    request: InitializeStoryRequest, narration: str
) -> DeriveMainQuestRequest:
    """The first quest: no story yet besides the prompt and the opening."""
    return DeriveMainQuestRequest(
        configuration=request.configuration,
        initial_prompt=request.initial_prompt,
        summaries=(),
        recent_turns=(),
        narration=narration,
        player_characters=tuple(
            seed.name for seed in request.controllable_characters
        ),
        ended_quests=(),
    )


def _world_extraction_failure(
    error: StoryTurnError | ContextSelectionError,
) -> StoryInitializationError:
    """A failed extraction as the initialization reports it."""
    if isinstance(error, StoryTurnError) and error.cause is not None:
        return extraction_model_failure(error.cause)
    return StoryInitializationError(
        StoryInitializationErrorKind.INVALID_CONFIGURATION,
        StoryInitializationStage.WORLD_EXTRACTION,
        error.message,
    )
