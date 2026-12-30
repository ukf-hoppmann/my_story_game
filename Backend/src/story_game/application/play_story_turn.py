"""Application workflow for one complete story turn."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import partial
from typing import TypeAlias

from story_game.application.world_approval.approve_story_turn_changes import (
    ApproveStoryTurnChanges,
    ApproveStoryTurnChangesRequest,
)
from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.diagnostics import DiagnosticsLog, NullDiagnosticsLog
from story_game.application.extract_story_turn_changes import (
    ExtractStoryTurnChanges,
    ExtractStoryTurnChangesRequest,
)
from story_game.application.llm import SummarizedTurn
from story_game.application.main_quest.follow_main_quest import (
    FollowMainQuest,
    FollowMainQuestRequest,
)
from story_game.application.game_state import (
    CommitCompletedTurn,
    CommitCompletedTurnRequest,
    LoadGame,
    LoadGameRequest,
)
from story_game.application.game_state.error_mapping import map_game_state_error
from story_game.application.game_state.errors import GameStateOperationError
from story_game.application.generate_story import GenerateStory, GenerateStoryRequest
from story_game.application.game_state.errors import RunConflict
from story_game.application.player_input import PlayerInputStatus
from story_game.application.ports import GameStateStoreError, PlayerInputStore
from story_game.application.run_initiator import RunInitiator
from story_game.application.proposals import ProposedChangeSet
from story_game.application.story_turn_context import (
    SelectStoryTurnContext,
    SelectStoryTurnContextRequest,
)
from story_game.application.story_turn_context_errors import ContextSelectionError
from story_game.application.story_turn_errors import StoryTurnError, StoryTurnErrorKind
from story_game.application.story_summary import SummaryPolicy
from story_game.application.summarize_story import SummarizeStory, SummarizeStoryRequest
from story_game.application.turn_call_pool import TurnCallPool
from story_game.application.world_tidying.tidy_world import TidyWorld, TidyWorldRequest
from story_game.application.turn_schedule import TurnSchedulePolicy
from story_game.application.world_tracking import WorldTrackingPolicy
from story_game.domain import (
    ApprovedChangeSet,
    GameRun,
    GameRunStatus,
    GameState,
    StableId,
    StorySummarySegment,
)


StoryTurnWorkflowError: TypeAlias = (
    StoryTurnError | ContextSelectionError | GameStateOperationError
)


@dataclass(frozen=True, slots=True)
class PlayedStoryTurn:
    """The persisted turn, plus what went wrong without invalidating it."""

    state: GameState
    proposed_changes: ProposedChangeSet | None = None
    """The untrusted proposal behind this turn, with the model's own reasons.

    Transient and never persisted; kept so a caller can show what the model
    wanted and why.
    """

    summary_failure: StoryTurnError | None = None
    """Set when a summary was due with this turn but the new segment could not
    be produced.

    Prose and world changes are already paid for by then, so losing the whole
    turn over its summary segment would be the worse trade. The turn stands;
    the failure stays visible so a caller can show it instead of silently
    drifting without that segment; a later turn catches up. ``None`` on turns
    with no summary due, since no segment is even attempted then.
    """

    continuation_options: tuple[str, ...] = ()
    """Suggested next-action choices for the player, from this turn's narration.

    Transient UI presentation data: never part of
    ``GameState`` or a persisted ``StoryTurn``.
    """


@dataclass(frozen=True, slots=True)
class PlayStoryTurnRequest:
    """Which stored, ``pending`` input to narrate, in which run, as whom.

    The text is read from the stored input; the caller does not repeat it.
    """

    run_id: StableId
    initiator: RunInitiator
    input_id: StableId


class PlayStoryTurn:
    """Load, select, narrate, extract, approve and commit one turn.

    The order is deliberately visible here rather than hidden in wiring. The
    summary needs only the narration, so the schedule may let it run next to
    the extraction. So does the check of the main quest (with quests and world
    tracking on), whose answer the approval needs; a turn never asks for a new
    quest. With a due summary the older entries of the world are offered for
    tidying, queued behind the other calls. All model calls happen outside the database transaction, so
    any failure before the commit simply leaves the previous revision standing.
    """

    def __init__(
        self,
        load_game: LoadGame,
        select_context: SelectStoryTurnContext,
        generate_story: GenerateStory,
        extract_changes: ExtractStoryTurnChanges,
        approve_changes: ApproveStoryTurnChanges,
        summarize_story: SummarizeStory,
        commit_turn: CommitCompletedTurn,
        *,
        follow_main_quest: FollowMainQuest,
        tidy_world: TidyWorld,
        inputs: PlayerInputStore,
        summary_policy: SummaryPolicy,
        world_tracking: WorldTrackingPolicy,
        turn_schedule: TurnSchedulePolicy,
        new_id: Callable[[], StableId] = StableId.new,
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    ) -> None:
        self._load_game = load_game
        self._select_context = select_context
        self._generate_story = generate_story
        self._extract_changes = extract_changes
        self._approve_changes = approve_changes
        self._summarize_story = summarize_story
        self._commit_turn = commit_turn
        self._follow_main_quest = follow_main_quest
        self._tidy_world = tidy_world
        self._inputs = inputs
        self._summary_policy = summary_policy
        self._world_tracking = world_tracking
        self._turn_schedule = turn_schedule
        self._new_id = new_id
        self._now = now
        self._diagnostics = diagnostics

    def apply(
        self, request: PlayStoryTurnRequest
    ) -> OperationResult[PlayedStoryTurn, StoryTurnWorkflowError]:
        loaded = self._load_game.apply(
            LoadGameRequest(
                request.run_id, request.initiator.issuer, request.initiator.subject
            )
        )
        if isinstance(loaded, Failure):
            return loaded
        run, state = loaded.data.run, loaded.data.state
        self._diagnostics.trace(
            "play_story_turn.start",
            run_id=request.run_id,
            input_id=request.input_id,
            turn_number=state.story.current_turn_sequence + 1,
        )
        # The run name is user-written text: content channel only (TASK-075).
        self._diagnostics.content(
            "game_run.name", run_id=str(run.id), name=run.name
        )

        if run.status is not GameRunStatus.ACTIVE:
            return Failure(
                StoryTurnError(
                    StoryTurnErrorKind.RUN_NOT_ACTIVE,
                    "In diesem GameRun kann kein Zug gespielt werden, solange "
                    "er nicht aktiv ist.",
                )
            )

        controlled = _controlled_entity_ids(run, request.initiator)
        if isinstance(controlled, Failure):
            return controlled

        try:
            stored = self._inputs.get(request.run_id, request.input_id)
        except GameStateStoreError as error:
            return Failure(map_game_state_error(error))
        if stored.status is not PlayerInputStatus.PENDING:
            return Failure(RunConflict("Die Eingabe läuft nicht mehr."))

        return self._play(request, stored.text, state, controlled.data)

    def _play(
        self,
        request: PlayStoryTurnRequest,
        player_input: str | None,
        state: GameState,
        controlled: tuple[StableId, ...],
    ) -> OperationResult[PlayedStoryTurn, StoryTurnWorkflowError]:
        context = self._select_context.apply(
            SelectStoryTurnContextRequest(state, controlled, player_input)
        )
        if isinstance(context, Failure):
            return context

        narrated = self._generate_story.apply(
            GenerateStoryRequest(
                context.data, state.configuration, player_input
            )
        )
        if isinstance(narrated, Failure):
            return narrated

        window = self._summary_policy.window(
            state.story, SummarizedTurn(player_input, narrated.data.text)
        )
        summary_request = (
            SummarizeStoryRequest(window.turns, state.configuration)
            if window is not None
            else None
        )
        schedule = self._turn_schedule.schedule()
        self._diagnostics.trace(
            "play_story_turn.schedule",
            max_parallel_calls=schedule.max_parallel_calls,
            summary_alongside_extraction=schedule.summary_runs_alongside,
        )
        with TurnCallPool(schedule.max_parallel_calls) as pool:
            if self._world_tracking.extraction_enabled():
                summary_alongside = (
                    pool.queue_behind(partial(self._summarize_story.apply, summary_request))
                    if summary_request is not None and schedule.summary_runs_alongside
                    else None
                )
                # Queued after the summary: of five calls this one waits.
                quest_call = (
                    pool.queue_behind(
                        partial(
                            self._follow_main_quest.apply,
                            FollowMainQuestRequest(state, narrated.data.text),
                        )
                    )
                    if state.configuration.quests_enabled
                    else None
                )
                # Tidying goes with the summary and comes last.
                tidy_call = (
                    pool.queue_behind(
                        partial(
                            self._tidy_world.apply,
                            TidyWorldRequest(state, narrated.data.text, window),
                        )
                    )
                    if window is not None
                    else None
                )
                extracted = self._extract_changes.apply(
                    ExtractStoryTurnChangesRequest(
                        state.world,
                        controlled,
                        state.configuration,
                        narrated.data.text,
                        base_revision=state.revision.value,
                        pool=pool,
                    )
                )
                if isinstance(extracted, Failure):
                    return extracted

                main_quest = None
                if quest_call is not None:
                    followed = pool.result_of(quest_call)
                    # A failed main-quest call never fails the turn.
                    if isinstance(followed, Success):
                        main_quest = followed.data

                tidying = None
                if tidy_call is not None:
                    tidied = pool.result_of(tidy_call)
                    # Neither does a failed tidying call.
                    if isinstance(tidied, Success):
                        tidying = tidied.data

                approved = self._approve_changes.apply(
                    ApproveStoryTurnChangesRequest(
                        state,
                        extracted.data,
                        main_quest,
                        narrated.data.text,
                        tidying,
                    )
                )
                if isinstance(approved, Failure):
                    return approved
                changes, proposed = approved.data.approved, approved.data.proposed
            else:
                # World tracking is off (llm-integration §6c): no Extraction, and
                # the turn commits an empty change set on the regular path.
                summary_alongside = None
                changes = ApprovedChangeSet(self._new_id(), state.revision)
                proposed = None

            if summary_request is None:
                summarized = None
            elif summary_alongside is not None:
                summarized = pool.result_of(summary_alongside)
            else:
                summarized = self._summarize_story.apply(summary_request)

        new_summary_segment: StorySummarySegment | None = None
        summary_failure: StoryTurnError | None = None
        if isinstance(summarized, Failure):
            summary_failure = summarized.error
        elif summarized is not None and window is not None:
            new_summary_segment = StorySummarySegment(
                window.from_sequence,
                window.through_sequence,
                summarized.data.text,
                state.revision.next(),
            )

        committed = self._commit_turn.apply(
            CommitCompletedTurnRequest(
                run_id=request.run_id,
                changes=changes,
                turn_id=self._new_id(),
                input_id=request.input_id,
                player_input=player_input,
                narration=narrated.data.text,
                new_summary_segment=new_summary_segment,
                completed_at=self._now(),
                continuation_options=narrated.data.continuation_options,
            )
        )
        if isinstance(committed, Failure):
            return committed
        self._diagnostics.trace(
            "play_story_turn.done",
            run_id=request.run_id,
            revision=committed.data.revision.value,
        )
        return Success(
            PlayedStoryTurn(
                committed.data,
                proposed,
                summary_failure,
                narrated.data.continuation_options,
            )
        )


def _controlled_entity_ids(
    run: GameRun, initiator: RunInitiator
) -> OperationResult[tuple[StableId, ...], StoryTurnError]:
    """Find which figures the caller steers, if any.

    Director control may bind zero, one, or several figures, so an empty
    tuple is a valid answer and not an error. The "caller is not a member"
    branch below is unreachable in practice — ``LoadGame`` (called just
    before this) already rejects that identity — but is kept as an explicit
    invariant rather than an assertion, since it is cheap and guards against
    the two checks ever drifting apart.
    """
    for member in run.members:
        if member.identity == (initiator.issuer, initiator.subject):
            return Success(member.controlled_entity_ids)
    return Failure(
        StoryTurnError(
            StoryTurnErrorKind.UNKNOWN_MEMBER,
            "Die aufrufende Identität gehört nicht zu diesem GameRun.",
        )
    )
