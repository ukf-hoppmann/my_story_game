"""Ask what of the older entries of the world no longer matters."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.diagnostics import (
    DiagnosticsLog,
    NullDiagnosticsLog,
    WorldTidyFailed,
)
from story_game.application.llm import (
    GenerationConfigurationResolver,
    WorldTidyPort,
    WorldTidyPromptResolver,
)
from story_game.application.resolve_mentioned_entities import ResolveMentionedEntities
from story_game.application.story_summary import SummaryWindow
from story_game.application.story_turn_errors import StoryTurnError
from story_game.application.world_tidying.find_obsolete_entries import (
    FindObsoleteEntries,
    FindObsoleteEntriesRequest,
)
from story_game.application.world_tidying.models import TidyProposal
from story_game.application.world_tidying.select_tidy_candidates import (
    SelectTidyCandidates,
    SelectTidyCandidatesRequest,
)
from story_game.domain import GameState, StorySequence

SUMMARY_COUNT = 3
"""How many of the latest summaries go along, as into the story prompt."""


@dataclass(frozen=True, slots=True)
class TidyWorldRequest:
    game_state: GameState
    """The state before the turn."""
    narration: str
    """The new narration of the turn."""
    window: SummaryWindow
    """The turns of the summary due with this turn; only their narrations are
    used, never a player input."""


class TidyWorld:
    """Select the older entries, then ask about them.

    Without an entry to offer no call is made. A failed call is logged, not
    repeated, and never fails the turn: the next pass comes anyway. The result
    is a candidate the approval of the turn decides about, or ``None``.
    """

    def __init__(
        self,
        select_candidates: SelectTidyCandidates,
        find_obsolete: FindObsoleteEntries,
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    ) -> None:
        self._select_candidates = select_candidates
        self._find_obsolete = find_obsolete
        self._diagnostics = diagnostics

    def apply(
        self, request: TidyWorldRequest
    ) -> OperationResult[TidyProposal | None, StoryTurnError]:
        state = request.game_state
        sequence = StorySequence(state.story.current_turn_sequence + 1)
        selected = self._select_candidates.apply(
            SelectTidyCandidatesRequest(state.world, sequence, request.narration)
        )
        if isinstance(selected, Failure):
            return self._skipped(selected.error.kind.value)
        if selected.data.is_empty:
            return Success(None)
        narrations = tuple(turn.narration for turn in request.window.turns)
        if request.window.through_sequence.value < sequence.value:
            narrations += (request.narration,)
        found = self._find_obsolete.apply(
            FindObsoleteEntriesRequest(
                state.world,
                selected.data,
                tuple(s.text for s in state.story.summaries[-SUMMARY_COUNT:]),
                narrations,
                state.configuration,
            )
        )
        if isinstance(found, Failure):
            return self._skipped(found.error.kind.value)
        return Success(found.data)

    def _skipped(self, error_kind: str) -> Success[TidyProposal | None]:
        self._diagnostics.record(WorldTidyFailed(error_kind=error_kind))
        return Success(None)


def build_tidy_world(
    prompt_resolver: WorldTidyPromptResolver,
    generation_configuration_resolver: GenerationConfigurationResolver,
    finder: WorldTidyPort,
    diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
) -> TidyWorld:
    """Wire the tidying of a turn."""
    return TidyWorld(
        SelectTidyCandidates(ResolveMentionedEntities()),
        FindObsoleteEntries(
            prompt_resolver, generation_configuration_resolver, finder, diagnostics
        ),
        diagnostics,
    )


__all__ = ["TidyWorld", "TidyWorldRequest", "build_tidy_world"]
