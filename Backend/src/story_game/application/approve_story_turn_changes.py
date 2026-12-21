"""Turn one untrusted turn proposal into an approved change set, or reject it."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Callable

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.diagnostics import (
    DiagnosticsLog,
    NullDiagnosticsLog,
    ProposalItemDropped,
    ProposalRejected,
    RefShape,
    ref_shape,
)
from story_game.application.extract_story_turn_changes import ExtractedTurnChanges
from story_game.application.llm import (
    CandidateEntity,
    CandidateEntityUpdate,
    CandidateFact,
    CandidateLink,
)
from story_game.application.proposal_trace import trace_proposal
from story_game.application.proposals import (
    ProposalEvidence,
    ProposedChange,
    ProposedChangeSet,
)
from story_game.application.story_turn_errors import StoryTurnError, StoryTurnErrorKind
from story_game.domain import (
    ActorProfile,
    ActorRole,
    AddFact,
    AddLink,
    ApprovedChangeSet,
    Condition,
    CreateEntity,
    DomainError,
    EntityKind,
    EntityLink,
    Fact,
    GameState,
    InvariantCode,
    RemoveFact,
    RemoveLink,
    SetSceneLocations,
    StableId,
    StateOperation,
    UpdateEntity,
    Visibility,
    WorldEntity,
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


_JustifiedOperation = tuple[StateOperation, "str | None"]
"""One approved operation together with the quote the model offered for it."""


class _UnknownReference(Exception):
    """A handle or local reference the proposal cannot resolve.

    ``str(error)`` is the user-facing text and may contain the model's value;
    the diagnostics only get ``area``, ``shape`` and ``reason`` (a domain text).
    """

    def __init__(
        self,
        message: str,
        *,
        shape: RefShape | None = None,
        area: str | None = None,
        reason: str | None = None,
    ) -> None:
        super().__init__(message)
        self.shape = shape
        self.area = area
        self.reason = reason


class _ItemRejected(Exception):
    """The domain refused to build one proposal item (e.g. a link to itself)."""

    def __init__(self, area: str, index: int, error: DomainError) -> None:
        super().__init__(str(error))
        self.area = area
        self.index = index
        self.error = error


class _Provenance:
    """Which proposal item caused which ID, so a rejection can name its item.

    Filled while the operations are assembled: every ID the approval assigns
    (new entities, links, facts) and every existing ID it addresses (updates,
    removals) is remembered with the area and position of its proposal item.
    """

    def __init__(self) -> None:
        self.items: dict[StableId, tuple[str, int]] = {}
        self.scene: list[tuple[int, StableId]] = []

    def remember(self, entity_id: StableId, area: str, index: int) -> None:
        self.items.setdefault(entity_id, (area, index))


class ApproveStoryTurnChanges:
    """Resolve, propose and approve — or discard the proposal as a whole.

    This is the single funnel every extraction variant has to pass, so later
    specialised calls can reuse it unchanged. Nothing here writes state: the
    approved set is handed on and only committed elsewhere.
    """

    def __init__(
        self,
        new_id: Callable[[], StableId] = StableId.new,
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    ) -> None:
        self._new_id = new_id
        self._diagnostics = diagnostics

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
        provenance = _Provenance()
        entities: dict[str, StableId] = {}
        try:
            entities = self._entity_references(candidate, projection, provenance)
            operations = self._operations(
                candidate, projection, entities, state, provenance
            )
        except _ItemRejected as rejected:
            return self._domain_rejection(
                rejected.error, state, candidate, entities, provenance,
                area=rejected.area, index=rejected.index,
            )
        except _UnknownReference as error:
            self._diagnostics.record(
                ProposalRejected(area=error.area, ref_shape=error.shape, reason=error.reason)
            )
            return Failure(
                StoryTurnError(
                    StoryTurnErrorKind.INVALID_CANDIDATE_REFERENCE, str(error)
                )
            )

        # The transient proposal is the documented boundary between untrusted
        # model output and canonical state. It is where the model's own
        # justification lives; today nothing reviews it yet, so it is built and
        # approved in one go.
        proposed = ProposedChangeSet(
            id=self._new_id(),
            base_revision=state.revision,
            changes=tuple(
                ProposedChange(
                    id=self._new_id(),
                    operation=operation,
                    evidence=ProposalEvidence(
                        source="turn_extraction", excerpt=evidence
                    ),
                    visibility=Visibility.public(),
                )
                for operation, evidence in operations
            ),
        )
        approved = ApprovedChangeSet(
            proposal_id=proposed.id,
            base_revision=proposed.base_revision,
            changes=tuple(change.operation for change in proposed.changes),
        )

        try:
            state.apply(approved)
        except DomainError as error:
            return self._domain_rejection(
                error, state, candidate, entities, provenance
            )
        self._diagnostics.trace(
            "approve_story_turn_changes.approved",
            content=self._diagnostics.content(
                "approve_story_turn_changes.approved", approved=approved
            ),
        )
        return Success(ApprovedTurnChanges(approved, proposed))

    def _domain_rejection(
        self,
        error: DomainError,
        state: GameState,
        candidate,
        entities: dict[str, StableId],
        provenance: _Provenance,
        *,
        area: str | None = None,
        index: int | None = None,
    ) -> OperationResult[ApprovedTurnChanges, StoryTurnError]:
        """Report a domain rejection with code and the proposal item behind it.

        The user text stays the domain text; the diagnostics get only codes,
        areas, positions and kinds — never a name or a model-written value.
        """
        code = getattr(error, "code", InvariantCode.UNCLASSIFIED)
        subject = getattr(error, "subject_id", None)
        if area is None and subject is not None and subject in provenance.items:
            area, index = provenance.items[subject]
        if area is None and code.name.startswith("SCENE_"):
            area = "scene"
            index = next((i for i, scene_id in provenance.scene if scene_id == subject), None)
        total = (
            len(candidate.new_entities)
            + len(candidate.entity_updates)
            + len(candidate.added_links)
            + len(candidate.removed_links)
            + len(candidate.added_facts)
            + len(candidate.removed_facts)
            + len(candidate.scene)
        )
        details: dict[str, object] = {}
        if area == "added_links" and index is not None:
            item = candidate.added_links[index]
            kinds = {entity.id: entity.kind for entity in state.world.entities}
            new_ids = {entities.get(new.local_ref) for new in candidate.new_entities}
            for new in candidate.new_entities:
                kinds[entities[new.local_ref]] = new.kind
            source = entities.get(item.source_ref)
            target = entities.get(item.target_ref)
            details = dict(
                link_kind=item.kind,
                source_kind=kinds.get(source),
                target_kind=kinds.get(target),
                source_new=source in new_ids,
                target_new=target in new_ids,
            )
        self._diagnostics.record(
            ProposalRejected(
                reason=str(error),
                area=area,
                code=code,
                index=index,
                lost_items=total - 1 if area is not None and index is not None else total,
                **details,
            )
        )
        return Failure(StoryTurnError(StoryTurnErrorKind.DOMAIN_REJECTION, str(error)))

    def _entity_references(
        self, candidate, projection, provenance: _Provenance
    ) -> dict[str, StableId]:
        """Map every usable entity reference of this turn to a stable ID."""
        references = dict(projection.entity_handles)
        for index, item in enumerate(candidate.new_entities):
            if item.local_ref in references:
                raise _UnknownReference(
                    f"Die lokale Referenz {item.local_ref!r} ist bereits vergeben.",
                    shape=ref_shape(item.local_ref),
                    area="new_entities",
                )
            references[item.local_ref] = self._new_id()
            provenance.remember(references[item.local_ref], "new_entities", index)
        return references

    def _operations(
        self,
        candidate,
        projection,
        entities: dict[str, StableId],
        state: GameState,
        provenance: _Provenance,
    ) -> tuple[_JustifiedOperation, ...]:
        operations: list[_JustifiedOperation] = [
            *self._created(candidate.new_entities, entities),
            *self._updated(candidate.entity_updates, entities, state, provenance),
            # Removals come first so a move does not briefly claim two places.
            *self._each(
                "removed_links",
                candidate.removed_links,
                lambda item, index: (
                    RemoveLink(
                        self._remembered(
                            _resolve(item.handle, projection.link_handles),
                            provenance, "removed_links", index,
                        )
                    ),
                    item.evidence,
                ),
            ),
            *self._added_links(candidate.added_links, entities, provenance),
            *self._each(
                "removed_facts",
                candidate.removed_facts,
                lambda item, index: (
                    RemoveFact(
                        self._remembered(
                            _resolve(item.handle, projection.fact_handles),
                            provenance, "removed_facts", index,
                        )
                    ),
                    item.evidence,
                ),
            ),
            *self._added_facts(candidate.added_facts, entities, provenance),
        ]
        scene = self._each(
            "scene",
            candidate.scene,
            lambda item, index: (
                self._scene_location(
                    _resolve(item.reference, entities), provenance, index
                ),
                item.evidence,
            ),
        )
        if scene:
            operations.append(
                (SetSceneLocations(tuple(ref for ref, _ in scene)), scene[0][1])
            )
        return tuple(operations)

    @staticmethod
    def _remembered(
        entity_id: StableId, provenance: _Provenance, area: str, index: int
    ) -> StableId:
        provenance.remember(entity_id, area, index)
        return entity_id

    @staticmethod
    def _scene_location(
        entity_id: StableId, provenance: _Provenance, index: int
    ) -> StableId:
        provenance.scene.append((index, entity_id))
        return entity_id

    def _each(self, area: str, items, build) -> tuple[_JustifiedOperation, ...]:
        """Build one result per item, dropping those with an unknown reference.

        TEMPORARY (TASK-042): a weaker model regularly invents a handle or
        names a label instead. Discarding the whole turn for one such item made
        the game unplayable, so only the offending item is dropped and the rest
        of the proposal still goes through the normal validation.
        """
        built = []
        for index, item in enumerate(items):
            try:
                built.append(build(item, index))
            except _UnknownReference as error:
                self._diagnostics.record(
                    ProposalItemDropped(area=area, ref_shape=error.shape, reason=error.reason)
                )
            except DomainError as error:
                raise _ItemRejected(area, index, error) from error
        return tuple(built)

    def _created(
        self, items: tuple[CandidateEntity, ...], entities: dict[str, StableId]
    ) -> tuple[_JustifiedOperation, ...]:
        return tuple(
            (CreateEntity(
                WorldEntity(
                    id=entities[item.local_ref],
                    kind=item.kind,
                    label=item.label,
                    description=item.description,
                    actor=(
                        ActorProfile(ActorRole.NEUTRAL)
                        if item.kind is EntityKind.CHARACTER
                        else None
                    ),
                    conditions=tuple(
                        Condition(condition.name, condition.description)
                        for condition in item.conditions
                    ),
                    aliases=item.aliases,
                )
            ), item.evidence)
            for item in items
        )

    def _updated(
        self,
        items: tuple[CandidateEntityUpdate, ...],
        entities: dict[str, StableId],
        state: GameState,
        provenance: _Provenance,
    ) -> tuple[_JustifiedOperation, ...]:
        def update(item: CandidateEntityUpdate, index: int) -> _JustifiedOperation:
            entity_id = _resolve(item.handle, entities)
            provenance.remember(entity_id, "entity_updates", index)
            try:
                current = state.world.entity(entity_id)
            except DomainError as error:
                raise _UnknownReference(str(error), reason=str(error)) from error
            changes: dict[str, object] = {}
            if item.description is not None:
                changes["description"] = item.description
            if item.conditions is not None:
                changes["conditions"] = tuple(
                    Condition(condition.name, condition.description)
                    for condition in item.conditions
                )
            if item.aliases is not None:
                changes["aliases"] = item.aliases
            return UpdateEntity(replace(current, **changes)), item.evidence

        return self._each("entity_updates", items, update)

    def _added_links(
        self,
        items: tuple[CandidateLink, ...],
        entities: dict[str, StableId],
        provenance: _Provenance,
    ) -> tuple[_JustifiedOperation, ...]:
        def link(item: CandidateLink, index: int) -> _JustifiedOperation:
            built = EntityLink(
                id=self._new_id(),
                source_id=_resolve(item.source_ref, entities),
                target_id=_resolve(item.target_ref, entities),
                kind=item.kind,
                quantity=item.quantity,
                description=item.description,
            )
            provenance.remember(built.id, "added_links", index)
            return AddLink(built), item.evidence

        return self._each("added_links", items, link)

    def _added_facts(
        self,
        items: tuple[CandidateFact, ...],
        entities: dict[str, StableId],
        provenance: _Provenance,
    ) -> tuple[_JustifiedOperation, ...]:
        def fact(item: CandidateFact, index: int) -> _JustifiedOperation:
            built = Fact(
                id=self._new_id(),
                statement=item.statement,
                subject_id=(
                    None
                    if item.subject_ref is None
                    else _resolve(item.subject_ref, entities)
                ),
            )
            provenance.remember(built.id, "added_facts", index)
            return AddFact(built), item.evidence

        return self._each("added_facts", items, fact)


def _resolve(reference: str, known: dict[str, StableId]) -> StableId:
    try:
        return known[reference]
    except KeyError as error:
        raise _UnknownReference(
            f"Unbekannte Referenz: {reference!r}", shape=ref_shape(reference)
        ) from error
