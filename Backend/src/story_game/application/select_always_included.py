"""Select the frame every story turn carries, regardless of its text."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.story_turn_context_errors import (
    ContextSelectionError,
    ContextSelectionErrorKind,
)
from story_game.application.story_turn_context_models import (
    AlwaysIncludedContext,
    EntityCandidate,
    SelectionBudget,
    SelectionPriority,
)
from story_game.domain import (
    GameState,
    GoalKind,
    GoalStatus,
    InvalidReferenceError,
    StableId,
    WorldEntity,
)


@dataclass(frozen=True, slots=True)
class SelectAlwaysIncludedRequest:
    game_state: GameState
    controlled_entity_ids: tuple[StableId, ...]
    budget: SelectionBudget


class SelectAlwaysIncluded:
    """Collect the values a turn needs even when the text mentions nothing."""

    def apply(
        self, request: SelectAlwaysIncludedRequest
    ) -> OperationResult[AlwaysIncludedContext, ContextSelectionError]:
        state = request.game_state
        controlled: list[WorldEntity] = []
        candidates: list[EntityCandidate] = []
        for entity_id in request.controlled_entity_ids:
            try:
                entity = state.world.entity(entity_id)
            except InvalidReferenceError:
                return Failure(
                    ContextSelectionError(
                        ContextSelectionErrorKind.UNKNOWN_CONTROLLED_ENTITY,
                        "Die gesteuerte Figur gehört nicht zu dieser Revision.",
                    )
                )
            controlled.append(entity)
            candidates.append(
                EntityCandidate(
                    entity.id,
                    SelectionPriority.ALWAYS,
                    "gesteuerte Figur",
                )
            )

        turns = state.story.turns
        # Every turn after the last summary segment goes verbatim, because no
        # segment holds it yet; between the two bounds of the budget.
        covered = (
            state.story.summaries[-1].through_sequence.value
            if state.story.summaries
            else 0
        )
        recent_count = min(
            max(len(turns) - covered, request.budget.recent_turn_count),
            request.budget.max_recent_turn_count,
        )
        recent = turns[-recent_count:] if recent_count else ()
        profile = state.configuration.prompt_profile
        k = request.budget.summary_segment_count
        summaries = state.story.summaries[-k:] if k else ()
        return Success(
            AlwaysIncludedContext(
                summaries=summaries,
                recent_turns=tuple(recent),
                rules=state.world.rules,
                main_goals=tuple(
                    goal
                    for goal in state.world.goals
                    if goal.kind is GoalKind.MAIN and goal.status is GoalStatus.OPEN
                ),
                controlled_entities=tuple(controlled),
                language=state.configuration.language,
                perspective=profile.perspective,
                control_mode=profile.control_mode,
                narrative_boundaries=state.configuration.narrative_boundaries,
                candidates=tuple(candidates),
            )
        )
