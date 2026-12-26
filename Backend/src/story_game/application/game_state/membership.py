"""The one check whether a caller may read or change a run (root rule 12)."""

from __future__ import annotations

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.ports import GameRunReader, GameStateStoreError
from story_game.domain import DomainError, GameRun, StableId

from .error_mapping import map_game_state_error
from .errors import GameStateOperationError, RunAccessDenied


def check_run_membership(run: GameRun, issuer: str, subject: str) -> RunAccessDenied | None:
    """``None`` for a member of ``run``, otherwise the denial to return."""
    if any(member.identity == (issuer, subject) for member in run.members):
        return None
    return RunAccessDenied("Die aufrufende Identität gehört nicht zu diesem GameRun.")


def load_member_run(
    reader: GameRunReader, run_id: StableId, issuer: str, subject: str
) -> OperationResult[GameRun, GameStateOperationError]:
    """Load a run for a caller; an unknown run is reported before the membership."""
    try:
        run = reader.load_run(run_id)
    except (GameStateStoreError, DomainError) as error:
        return Failure(map_game_state_error(error))
    denied = check_run_membership(run, issuer, subject)
    return Success(run) if denied is None else Failure(denied)
