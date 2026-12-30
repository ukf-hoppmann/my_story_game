"""Approve the initial extraction at game start, item by item."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Callable

from story_game.application.world_approval.build_approve_world_changes import (
    build_approve_world_changes,
)
from story_game.application.world_approval.approve_world_changes import (
    ApproveWorldChanges,
    ApproveWorldChangesRequest,
)
from story_game.application.world_approval.resolve_start_scene import (
    ResolveStartScene,
    ResolveStartSceneRequest,
)
from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.diagnostics import (
    DiagnosticsLog,
    NullDiagnosticsLog,
    ProposalOrigin,
    ProposalRejected,
)
from story_game.application.initialization_errors import (
    StoryInitializationError,
    StoryInitializationErrorKind,
    StoryInitializationStage,
)
from story_game.application.llm import CandidateLink, TurnChangeCandidate
from story_game.domain import (
    DomainError,
    RelationKind,
    StableId,
    WorldState,
)


@dataclass(frozen=True, slots=True)
class ApproveInitialWorldRequest:
    candidate: TurnChangeCandidate
    narration: str = ""
    """The opening the candidate was extracted from."""


def build_approve_initial_world(
    new_id: Callable[[], StableId] = StableId.new,
    diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
) -> ApproveInitialWorld:
    """Wire the initial approval with the shared approval and all its rules."""
    return ApproveInitialWorld(
        diagnostics,
        approve_world_changes=build_approve_world_changes(new_id, diagnostics),
        start_scene=ResolveStartScene(),
    )


class ApproveInitialWorld:
    """Turn the untrusted initial extraction into a canonical WorldState.

    The start scene is found first (``ResolveStartScene``, skipped with
    ``None``), because a new item without whereabouts lies there.

    Of the candidate only new entities, links, facts with who knows them and the
    scene are used: against an empty world there is nothing to change or remove. It runs through
    the shared ``ApproveWorldChanges`` funnel against that empty world, so an unusable item is dropped with what depends on
    it instead of rejecting the whole start. Every extracted character gets the
    neutral actor role there; promoting one to the player is a confirmation
    decision. There is no minimum: even a candidate that is dropped almost
    entirely yields a (possibly empty) world.
    """

    def __init__(
        self,
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
        *,
        approve_world_changes: ApproveWorldChanges,
        start_scene: ResolveStartScene | None = None,
    ) -> None:
        self._diagnostics = diagnostics
        self._approve_world_changes = approve_world_changes
        self._start_scene = start_scene

    def apply(
        self, request: ApproveInitialWorldRequest
    ) -> OperationResult[WorldState, StoryInitializationError]:
        found = request.candidate
        if self._start_scene is not None:
            found = self._start_scene.apply(ResolveStartSceneRequest(found)).data
        candidate = _opening_changes(found)
        approved = self._approve_world_changes.apply(
            ApproveWorldChangesRequest(
                world=WorldState(),
                candidate=candidate,
                origin=ProposalOrigin.INITIAL_WORLD,
                narration=request.narration,
            )
        )
        world = WorldState()
        try:
            for item in approved.data.operations:
                world = world.apply_operation(item.operation)
        except DomainError as error:  # pragma: no cover - the funnel validated it
            self._diagnostics.record(ProposalRejected(reason=str(error)))
            return Failure(
                StoryInitializationError(
                    StoryInitializationErrorKind.DOMAIN_REJECTION,
                    StoryInitializationStage.WORLD_EXTRACTION,
                    str(error),
                )
            )
        return Success(world)


def _opening_changes(candidate: TurnChangeCandidate) -> TurnChangeCandidate:
    """Normalize local references and keep only what an empty world can take."""
    return TurnChangeCandidate(
        new_entities=tuple(
            replace(item, local_ref=_reference_key(item.local_ref))
            for item in candidate.new_entities
        ),
        added_links=tuple(
            replace(
                item,
                source_ref=_reference_key(item.source_ref),
                target_ref=_reference_key(item.target_ref),
            )
            for item in _deduplicated_links(candidate.added_links)
        ),
        added_facts=tuple(
            replace(
                item,
                subject_ref=(
                    None if item.subject_ref is None else _reference_key(item.subject_ref)
                ),
            )
            for item in candidate.added_facts
        ),
        scene=tuple(
            replace(item, reference=_reference_key(item.reference))
            for item in candidate.scene
        ),
        knowledge=tuple(
            replace(item, knower_ref=_reference_key(item.knower_ref))
            for item in candidate.knowledge
        ),
    )


def _reference_key(value: str) -> str:
    return value.strip().casefold()


def _deduplicated_links(links: tuple[CandidateLink, ...]) -> tuple[CandidateLink, ...]:
    """Collapse exact-duplicate links, keeping the first occurrence.

    A model occasionally repeats the exact same relation (identical source,
    target, kind, quantity and description). That carries no information, and
    left in, the second one would count as a dropped duplicate. Two genuinely different targets for the same source and
    kind stay a real conflict.
    """
    seen: set[tuple[str, str, RelationKind, int | None, str]] = set()
    deduplicated: list[CandidateLink] = []
    for item in links:
        key = (
            _reference_key(item.source_ref),
            _reference_key(item.target_ref),
            item.kind,
            item.quantity,
            item.description,
        )
        if key in seen:
            continue
        seen.add(key)
        deduplicated.append(item)
    return tuple(deduplicated)
