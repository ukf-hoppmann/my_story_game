"""Turn one untrusted turn proposal into an approved change set, item by item."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from story_game.application.world_approval.build_approve_world_changes import (
    build_approve_world_changes,
)
from story_game.application.world_approval.approve_world_changes import (
    ApproveWorldChanges,
    ApproveWorldChangesRequest,
)
from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.diagnostics import (
    DiagnosticsLog,
    NullDiagnosticsLog,
    ProposalOrigin,
    ProposalRejected,
)
from story_game.application.extract_story_turn_changes import ExtractedTurnChanges
from story_game.application.main_quest.models import MainQuestCandidate
from story_game.application.proposal_trace import trace_proposal
from story_game.application.world_tidying.models import TidyProposal
from story_game.application.proposals import (
    ProposalEvidence,
    ProposedChange,
    ProposedChangeSet,
)
from story_game.application.story_turn_errors import StoryTurnError, StoryTurnErrorKind
from story_game.domain import (
    ApprovedChangeSet,
    DomainError,
    GameState,
    InvariantCode,
    StableId,
    StorySequence,
    Visibility,
)


@dataclass(frozen=True, slots=True)
class ApprovedTurnChanges:
    """What may be committed, plus the untrusted proposal it came from.

    The proposal travels along so the model's own justifications stay readable
    — otherwise asking for them would cost output tokens for data nobody can
    see. It is never persisted.
    """

    approved: ApprovedChangeSet
    proposed: ProposedChangeSet


@dataclass(frozen=True, slots=True)
class ApproveStoryTurnChangesRequest:
    game_state: GameState
    extracted: ExtractedTurnChanges
    main_quest: MainQuestCandidate | None = None
    narration: str = ""
    """The text the changes were extracted from."""
    tidying: TidyProposal | None = None


def build_approve_story_turn_changes(
    new_id: Callable[[], StableId] = StableId.new,
    diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
) -> ApproveStoryTurnChanges:
    """Wire the turn approval with the shared approval and all its rules."""
    return ApproveStoryTurnChanges(
        new_id,
        diagnostics,
        approve_world_changes=build_approve_world_changes(new_id, diagnostics),
    )


class ApproveStoryTurnChanges:
    """Approve a turn proposal and bind it to the turn's revision.

    The item-by-item approval is the shared ``ApproveWorldChanges`` funnel that
    every extraction variant passes, so later specialised calls can reuse it
    unchanged. This operation phrases the result as a proposed and an approved
    change set and checks it against the whole game state. Nothing here writes
    state: the approved set is handed on and only committed elsewhere.
    """

    def __init__(
        self,
        new_id: Callable[[], StableId] = StableId.new,
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
        *,
        approve_world_changes: ApproveWorldChanges,
    ) -> None:
        self._new_id = new_id
        self._diagnostics = diagnostics
        self._approve_world_changes = approve_world_changes

    def apply(
        self, request: ApproveStoryTurnChangesRequest
    ) -> OperationResult[ApprovedTurnChanges, StoryTurnError]:
        state = request.game_state
        candidate = request.extracted.candidate
        projection = request.extracted.projection
        self._diagnostics.trace(
            "approve_story_turn_changes.candidate",
            content=self._diagnostics.content(
                "approve_story_turn_changes.candidate", candidate=candidate
            ),
        )
        trace_proposal(self._diagnostics, candidate, projection, state.world.entities)

        result = self._approve_world_changes.apply(
            ApproveWorldChangesRequest(
                world=state.world,
                candidate=candidate,
                origin=ProposalOrigin.TURN,
                entity_handles=projection.entity_handles,
                link_handles=projection.link_handles,
                fact_handles=projection.fact_handles,
                sequence=StorySequence(state.story.current_turn_sequence + 1),
                main_quest=request.main_quest,
                narration=request.narration,
                tidying=request.tidying,
            )
        )
        proposed = ProposedChangeSet(
            id=self._new_id(),
            base_revision=state.revision,
            changes=tuple(
                ProposedChange(
                    id=self._new_id(),
                    operation=item.operation,
                    evidence=ProposalEvidence(
                        source="turn_extraction", excerpt=item.evidence
                    ),
                    visibility=Visibility.public(),
                )
                for item in result.data.operations
            ),
        )
        approved = ApprovedChangeSet(
            proposal_id=proposed.id,
            base_revision=proposed.base_revision,
            changes=(
                *(change.operation for change in proposed.changes),
                *result.data.expired,
                *result.data.tidied,
            ),
        )
        try:
            state.apply(approved)
        except DomainError as error:  # pragma: no cover - the fold validated it
            self._diagnostics.record(
                ProposalRejected(
                    reason=str(error),
                    code=getattr(error, "code", InvariantCode.UNCLASSIFIED),
                )
            )
            return Failure(StoryTurnError(StoryTurnErrorKind.DOMAIN_REJECTION, str(error)))
        self._diagnostics.trace(
            "approve_story_turn_changes.approved",
            content=self._diagnostics.content(
                "approve_story_turn_changes.approved", approved=approved
            ),
        )
        return Success(ApprovedTurnChanges(approved, proposed))
