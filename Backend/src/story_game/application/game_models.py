"""Typed values shared by game operations and their persistence ports."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from story_game.application.player_input import NewPlayerInput
from story_game.application.initialization_models import ProposedMainQuest
from story_game.domain import (
    ApprovedChangeSet,
    GameConfiguration,
    GameRole,
    GameRun,
    GameRunStatus,
    GameState,
    StableId,
    StateRevision,
    StorySummarySegment,
    StoryState,
    StoryTurn,
    WorldState,
)


@dataclass(frozen=True, slots=True)
class LoadedGame:
    run: GameRun
    state: GameState


@dataclass(frozen=True, slots=True)
class CachedGameRunProposal:
    """A not-yet-persisted initialization result awaiting caller confirmation.

    Held transiently by an ``InitialProposalStore`` between ``ProposeGameRun``
    and ``ConfirmGameRunProposal`` — never written to canonical persistence
    itself. ``issuer``/``subject`` pin the proposal to whoever requested it so
    a confirmation cannot be made against someone else's proposal.
    """

    issuer: str
    subject: str
    configuration: GameConfiguration
    story_state: StoryState
    world_state: WorldState
    suggested_title: str = ""
    continuation_options: tuple[str, ...] = ()
    """The opening's suggested next moves, stored with the run on confirmation."""
    main_quest: ProposedMainQuest | None = None


@dataclass(frozen=True, slots=True)
class GameRunProposal:
    """What a caller reviews before deciding to confirm or discard a run."""

    proposal_id: StableId
    story_state: StoryState
    world_state: WorldState
    suggested_player_entity_ids: tuple[StableId, ...] = ()
    suggested_title: str = ""
    continuation_options: tuple[str, ...] = ()
    """Suggested next-action choices from the opening narration.

    Transient UI presentation data, never part of ``story_state`` or a
    persisted ``GameState``.
    """
    main_quest: ProposedMainQuest | None = None


@dataclass(frozen=True, slots=True)
class RunSummary:
    """Read-optimized projection of one run for a "your runs" listing.

    Deliberately excludes the full ``GameState``/``WorldState`` snapshot so a
    list of many runs never forces loading a whole world per row.
    """

    run_id: StableId
    name: str
    status: GameRunStatus
    current_revision: StateRevision
    game_role: GameRole
    updated_at: datetime


@dataclass(frozen=True, slots=True)
class ConfigurationPersistenceRequest:
    run_id: StableId
    base_revision: StateRevision
    configuration: GameConfiguration


@dataclass(frozen=True, slots=True)
class StateChangePersistenceRequest:
    """World changes that are not part of a turn."""

    run_id: StableId
    changes: ApprovedChangeSet


@dataclass(frozen=True, slots=True)
class CompletedTurnPersistenceRequest:
    run_id: StableId
    changes: ApprovedChangeSet
    turn: StoryTurn
    new_summary_segment: StorySummarySegment | None
    input_id: StableId
    """The stored ``pending`` input this turn answers; set ``done`` in the commit."""
    continuation_options: tuple[str, ...] = ()
    """The run's suggested next moves after this turn; replaces the stored set.

    Not canonical: written next to, never into, the turn and the state.
    """


@dataclass(frozen=True, slots=True)
class RewindPersistenceRequest:
    """Rewind a run to the state before one answered input."""

    run_id: StableId
    base_revision: StateRevision
    """The revision the caller saw; a different current revision is a conflict."""
    input_id: StableId
    """The ``done`` input whose turn (and everything after it) is archived."""
    reopen_input: bool = False
    """Set that input back to ``pending`` (``turn_id`` and ``archived_at`` cleared)
    in the same transaction as the rewind."""
    replacement: NewPlayerInput | None = None
    """Store this input as ``pending`` in the same transaction as the rewind; the
    target input stays ``archived``. Mutually exclusive with ``reopen_input``."""

    def __post_init__(self) -> None:
        if self.reopen_input and self.replacement is not None:
            raise ValueError("Eine Eingabe wird entweder wieder geöffnet oder ersetzt")
        if self.replacement is not None and self.replacement.run_id != self.run_id:
            raise ValueError("Die Ersatz-Eingabe gehört zu einem anderen GameRun")
