"""Narrow persistence ports owned by the application layer."""

from __future__ import annotations

from typing import Protocol

from story_game.domain import GameRun, GameState, StableId, StateRevision

from .game_models import (
    CachedGameRunProposal,
    CompletedTurnPersistenceRequest,
    ConfigurationPersistenceRequest,
    RewindPersistenceRequest,
    StateChangePersistenceRequest,
    RunSummary,
)
from .player_input import (
    NewPlayerInput,
    PlayerInput,
    PlayerInputFailure,
)


class GameStateStoreError(Exception):
    """Base failure exposed by game persistence ports."""


class GameStateNotFoundError(GameStateStoreError):
    """The requested run or revision does not exist."""


class GameStateConflictError(GameStateStoreError):
    """A write lost its revision or uniqueness race."""


class GameStateTurnInProgressError(GameStateConflictError):
    """The run has a ``pending`` input, so it cannot be rewound."""


class GameStateConsistencyError(GameStateStoreError):
    """Stored rows cannot be reconstructed as valid Domain values."""


class GameRunCreator(Protocol):
    def create(
        self,
        run: GameRun,
        state: GameState,
        continuation_options: tuple[str, ...] = (),
    ) -> None:
        """Persist the run; ``continuation_options`` are the opening's suggested
        next moves, stored beside the state (not canonical)."""
        ...


class GameRunReader(Protocol):
    def load_run(self, run_id: StableId) -> GameRun: ...


class ContinuationOptionsReader(Protocol):
    def load_continuation_options(self, run_id: StableId) -> tuple[str, ...]:
        """The run's latest suggested next moves (empty when it has none).
        ``GameStateNotFoundError`` for an unknown run."""
        ...


class GameStateReader(Protocol):
    def load_state(
        self,
        run_id: StableId,
        *,
        revision: StateRevision | None = None,
    ) -> GameState: ...


class ConfigurationRevisionWriter(Protocol):
    def update_configuration(
        self, request: ConfigurationPersistenceRequest
    ) -> GameState: ...


class StateChangeWriter(Protocol):
    def commit_changes(self, request: StateChangePersistenceRequest) -> GameState:
        """Write world changes as a new revision without a turn.

        ``GameStateConflictError`` for a different current revision,
        ``GameStateTurnInProgressError`` while an input is ``pending``.
        """
        ...


class CompletedTurnWriter(Protocol):
    def commit_turn(self, request: CompletedTurnPersistenceRequest) -> GameState: ...


class RunRewinder(Protocol):
    def rewind(self, request: RewindPersistenceRequest) -> GameState:
        """Write a new revision that copies the state before the input's turn
        and archive that turn and everything after it, atomically.

        ``GameStateConflictError`` for a different current revision,
        ``GameStateTurnInProgressError`` while an input is ``pending``,
        ``GameStateNotFoundError`` when the run has no such ``done`` input.

        ``request.reopen_input`` or ``request.replacement`` sets the input of
        the re-run in the same transaction (a crash in between never leaves a
        rewound run without an open input); a replacement id that exists is a
        ``GameStateConflictError``.
        """
        ...


class PlayerInputStore(Protocol):
    """Stores player inputs before any model call; ``done`` is set only by
    ``CompletedTurnWriter.commit_turn``, in the turn's own transaction."""

    def create_pending(self, new_input: NewPlayerInput) -> PlayerInput:
        """Raises ``GameStateConflictError`` when the run has a pending input
        or the input id exists, ``GameStateNotFoundError`` for an unknown run."""
        ...

    def mark_failed(
        self, run_id: StableId, input_id: StableId, failure: PlayerInputFailure
    ) -> PlayerInput:
        """``pending`` -> ``failed``. ``GameStateNotFoundError`` for an unknown
        input, ``GameStateConflictError`` when it is not ``pending``."""
        ...

    def get(self, run_id: StableId, input_id: StableId) -> PlayerInput:
        """``GameStateNotFoundError`` when the run has no such input."""
        ...

    def open_input(self, run_id: StableId) -> PlayerInput | None:
        """The latest non-archived input that is ``pending`` or ``failed``."""
        ...

    def archive_failed(self, run_id: StableId) -> int:
        """``failed`` -> ``archived`` for every failed input of the run (its
        error is dropped); returns how many. ``pending`` and ``done`` stay."""
        ...

    def reopen_failed(self, run_id: StableId, input_id: StableId) -> PlayerInput:
        """``failed`` -> ``pending`` in one step (error dropped). The input of a
        turn that never ran has no rewind to join, so this is its own
        transaction. ``GameStateNotFoundError`` for an unknown input,
        ``GameStateConflictError`` when it is not ``failed`` or another input
        is ``pending``."""
        ...

    def replace_failed(
        self, run_id: StableId, input_id: StableId, new_input: NewPlayerInput
    ) -> PlayerInput:
        """Archive the ``failed`` input and store ``new_input`` as ``pending``
        in one transaction; nothing changes when either step fails. Errors as
        ``reopen_failed``, plus ``GameStateConflictError`` for an existing id."""
        ...

    def fail_all_pending(self, failure: PlayerInputFailure) -> int:
        """Set every ``pending`` input of every run to ``failed``; returns how many."""
        ...


class PlayableRunLister(Protocol):
    def list_for_member(self, issuer: str, subject: str) -> tuple[RunSummary, ...]: ...


class InitialProposalStore(Protocol):
    """Short-lived, caller-owned storage for a not-yet-persisted run proposal.

    Deliberately narrower than ``GameRunCreator``: nothing saved here is
    canonical persistence, so the port carries no revision or conflict
    semantics — just save, load, and delete by ``proposal_id``. An expired or
    unknown ``proposal_id`` is not an error at this boundary; ``load`` simply
    returns ``None`` and the caller (``ConfirmGameRunProposal``) turns that
    into a typed ``RunNotFound`` failure.
    """

    def save(self, proposal_id: StableId, proposal: CachedGameRunProposal) -> None: ...

    def load(self, proposal_id: StableId) -> CachedGameRunProposal | None: ...

    def delete(self, proposal_id: StableId) -> None: ...
