"""Create and atomically persist one completed story turn."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.diagnostics import (
    DiagnosticsLog,
    NullDiagnosticsLog,
    RevisionConflict,
)
from story_game.application.game_models import CompletedTurnPersistenceRequest
from story_game.application.ports import (
    CompletedTurnWriter,
    GameStateReader,
    GameStateStoreError,
)
from story_game.domain import (
    ApprovedChangeSet,
    DomainError,
    GameState,
    StableId,
    StorySequence,
    StorySummarySegment,
    StoryTurn,
)

from .error_mapping import map_game_state_error
from .errors import GameStateOperationError, RunConflict


@dataclass(frozen=True, slots=True)
class CommitCompletedTurnRequest:
    run_id: StableId
    changes: ApprovedChangeSet
    turn_id: StableId
    input_id: StableId
    player_input: str | None
    narration: str
    new_summary_segment: StorySummarySegment | None
    completed_at: datetime
    continuation_options: tuple[str, ...] = ()
    """Stored beside the turn as the run's latest suggestions (not canonical)."""


class CommitCompletedTurn:
    def __init__(
        self,
        writer: CompletedTurnWriter,
        reader: GameStateReader,
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    ) -> None:
        self.writer = writer
        self.reader = reader
        self._diagnostics = diagnostics

    def apply(
        self, request: CommitCompletedTurnRequest
    ) -> OperationResult[GameState, GameStateOperationError]:
        try:
            current = self.reader.load_state(request.run_id)
            sequence = StorySequence(current.story.current_turn_sequence + 1)
            resulting_revision = request.changes.base_revision.next()
            turn = StoryTurn(
                request.turn_id,
                sequence,
                request.player_input,
                request.narration,
                request.changes.base_revision,
                resulting_revision,
                request.completed_at,
                request.input_id,
            )
            state = self.writer.commit_turn(
                CompletedTurnPersistenceRequest(
                    request.run_id,
                    request.changes,
                    turn,
                    request.new_summary_segment,
                    request.input_id,
                    request.continuation_options,
                )
            )
        except (GameStateStoreError, DomainError) as error:
            mapped = map_game_state_error(error)
            if isinstance(mapped, RunConflict):
                self._diagnostics.record(
                    RevisionConflict(detail=mapped.detail, run_id=str(request.run_id))
                )
            return Failure(mapped)
        return Success(state)
