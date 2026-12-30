"""Turn a caller-confirmed proposal into one persisted DRAFT game run."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import Literal, TypeAlias

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.diagnostics import DiagnosticsLog, NullDiagnosticsLog
from story_game.application.game_models import CachedGameRunProposal, LoadedGame
from story_game.application.game_state import CreateGameRun, CreateGameRunRequest
from story_game.application.game_state.errors import GameStateOperationError, RunNotFound
from story_game.application.initialization_models import ProposedMainQuest, ProposedStage
from story_game.application.ports import InitialProposalStore
from story_game.application.run_initiator import RunInitiator
from story_game.application.world_approval.derive_fact_visibility import (
    DeriveFactVisibility,
    DeriveFactVisibilityRequest,
)
from story_game.domain import (
    ActorProfile,
    ActorRole,
    CharacterProfile,
    DomainError,
    EntityKind,
    GameRole,
    GameRun,
    GameRunMember,
    GameRunStatus,
    GameState,
    Goal,
    GoalStage,
    MAX_GOAL_STAGES,
    GoalKind,
    InvariantCode,
    SetFactVisibility,
    StableId,
    StateRevision,
    ValidationError,
    Visibility,
    WorldEntity,
    WorldState,
)

from .game_state.errors import StateRejected


ConfirmGameRunProposalError: TypeAlias = GameStateOperationError


@dataclass(frozen=True, slots=True)
class CharacterDecision:
    """The caller's Spieler/NPC/entfernen choice for one proposed character.

    ``description`` and ``profile`` replace the proposed texts as a whole;
    ``None`` keeps them.
    """

    entity_id: StableId
    role: Literal["player", "npc"]
    removed: bool = False
    description: str | None = None
    profile: CharacterProfile | None = None


@dataclass(frozen=True, slots=True)
class ItemDecision:
    """The caller's behalten/löschen choice for one proposed item."""

    entity_id: StableId
    removed: bool = False


@dataclass(frozen=True, slots=True)
class MainQuestEdit:
    """The caller's new texts for the proposed main quest; ``None`` keeps one."""

    title: str | None = None
    description: str | None = None
    stages: tuple[ProposedStage, ...] | None = None
    """A complete list; unlike a proposal it is rejected when unusable."""


@dataclass(frozen=True, slots=True)
class ConfirmGameRunProposalRequest:
    """Caller input needed to persist a previously generated proposal.

    ``run_name`` is optional: a blank or omitted value falls back to the
    cached proposal's model-suggested title at confirmation time (see
    ``ConfirmGameRunProposal.apply``), which is always non-blank.
    """

    proposal_id: StableId
    run_name: str | None
    initiator: RunInitiator
    character_decisions: tuple[CharacterDecision, ...] = ()
    item_decisions: tuple[ItemDecision, ...] = ()
    main_quest: MainQuestEdit | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "run_name", None if self.run_name is None else self.run_name.strip()
        )


class ConfirmGameRunProposal:
    """Apply the caller's edits to a cached proposal and persist it as DRAFT."""

    def __init__(
        self,
        proposal_store: InitialProposalStore,
        game_run_creator: CreateGameRun,
        derive_visibility: DeriveFactVisibility,
        *,
        new_id: Callable[[], StableId] = StableId.new,
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    ) -> None:
        self._proposal_store = proposal_store
        self._game_run_creator = game_run_creator
        self._derive_visibility = derive_visibility
        self._new_id = new_id
        self._now = now
        self._diagnostics = diagnostics

    def apply(
        self, request: ConfirmGameRunProposalRequest
    ) -> OperationResult[LoadedGame, ConfirmGameRunProposalError]:
        self._diagnostics.trace(
            "confirm_game_run_proposal.start", proposal_id=request.proposal_id
        )
        cached = self._proposal_store.load(request.proposal_id)
        if cached is None or not _owned_by(cached, request.initiator):
            # Same message whether the proposal never existed, already expired,
            # or belongs to someone else — existence of another caller's
            # proposal must not be observable from the response.
            return Failure(
                RunNotFound("Der Vorschlag wurde nicht gefunden oder ist abgelaufen.")
            )

        try:
            world = _apply_decisions(
                cached.world_state, request.character_decisions, request.item_decisions
            )
            control_mode = cached.configuration.prompt_profile.control_mode
            controlled_entity_ids = _controlled_entity_ids(world, control_mode)
            world = self._with_secrets_for(world, frozenset(controlled_entity_ids))
            quest = _confirmed_main_quest(cached.main_quest, request.main_quest)
            run_id = self._new_id()
            timestamp = self._now()
            run_name = (request.run_name or "").strip() or cached.suggested_title
            run = GameRun(
                id=run_id,
                name=run_name,
                status=GameRunStatus.DRAFT,
                current_revision=StateRevision(1),
                members=(
                    GameRunMember(
                        issuer=request.initiator.issuer,
                        subject=request.initiator.subject,
                        game_role=GameRole.OWNER,
                        controlled_entity_ids=controlled_entity_ids,
                    ),
                ),
                created_at=timestamp,
                updated_at=timestamp,
            )
            if quest is not None:
                # Only now are the roles settled that own the quest.
                goal = Goal(
                    id=self._new_id(),
                    kind=GoalKind.MAIN,
                    title=quest.title,
                    description=quest.description,
                    owner_entity_ids=controlled_entity_ids,
                    stages=tuple(
                        GoalStage(stage.text, stage.target) for stage in quest.stages
                    ),
                )
                world = replace(world, goals=(*world.goals, goal))
            state = GameState(
                run_id=run_id,
                revision=StateRevision(1),
                configuration=cached.configuration,
                world=world,
                story=cached.story_state,
            )
        except (DomainError, ValueError) as error:
            return Failure(StateRejected(str(error)))

        # The run name is user-written text: content channel only.
        self._diagnostics.content(
            "game_run.name", run_id=str(run_id), name=run_name
        )
        created = self._game_run_creator.apply(
            CreateGameRunRequest(run, state, cached.continuation_options)
        )
        if not isinstance(created, Failure):
            self._proposal_store.delete(request.proposal_id)
        self._diagnostics.trace(
            "confirm_game_run_proposal.done",
            run_id=run_id,
            success=not isinstance(created, Failure),
        )
        return created

    def _with_secrets_for(
        self, world: WorldState, players: frozenset[StableId]
    ) -> WorldState:
        """Secret facts with the level the confirmed roles give them."""
        for fact in world.facts:
            if fact.visibility == Visibility.public():
                continue
            visibility = self._derive_visibility.apply(
                DeriveFactVisibilityRequest(
                    True,
                    tuple(
                        entry.actor_id
                        for entry in world.knowledge
                        if entry.fact_id == fact.id and entry.forgotten_at is None
                    ),
                    players,
                )
            ).data
            world = world.apply_operation(SetFactVisibility(fact.id, visibility))
        return world


def _owned_by(cached: CachedGameRunProposal, initiator: RunInitiator) -> bool:
    return cached.issuer == initiator.issuer and cached.subject == initiator.subject


def _confirmed_main_quest(
    proposed: ProposedMainQuest | None, edit: MainQuestEdit | None
) -> ProposedMainQuest | None:
    """The proposed quest with the caller's texts; the caller cannot add one."""
    if edit is None:
        return proposed
    if proposed is None:
        raise ValueError("Der Vorschlag enthält keine Hauptquest, die geändert werden kann")
    stages = proposed.stages
    if edit.stages is not None:
        if not 1 <= len(edit.stages) <= MAX_GOAL_STAGES:
            raise ValueError(f"Die Quest braucht 1 bis {MAX_GOAL_STAGES} Etappen")
        # The domain checks text and target of each.
        stages = edit.stages
        for stage in stages:
            GoalStage(stage.text, stage.target)
    quest = ProposedMainQuest(
        proposed.title if edit.title is None else edit.title,
        proposed.description if edit.description is None else edit.description,
        stages,
    )
    return quest


def _apply_decisions(
    world: WorldState,
    character_decisions: tuple[CharacterDecision, ...],
    item_decisions: tuple[ItemDecision, ...],
) -> WorldState:
    """Remove rejected entities, set confirmed roles and texts, cascading cleanly.

    Locations, facts without a removed subject, and links between two
    surviving entities are carried over unchanged — only characters and
    items carry a caller decision. Any link or fact that referenced a removed
    entity is dropped along with it, and so is the knowledge of a removed
    character or about a dropped fact: reconstructing ``WorldState`` re-checks
    every Domain invariant, so a dangling reference would otherwise surface
    as the same "unknown reference" failure this feature exists to avoid.
    """
    decision_by_id = {decision.entity_id: decision for decision in character_decisions}
    removed_ids = {decision.entity_id for decision in character_decisions if decision.removed}
    removed_ids |= {decision.entity_id for decision in item_decisions if decision.removed}

    entities = tuple(
        _with_decision(entity, decision_by_id.get(entity.id))
        for entity in world.entities
        if entity.id not in removed_ids
    )
    links = tuple(
        link
        for link in world.links
        if link.source_id not in removed_ids and link.target_id not in removed_ids
    )
    facts = tuple(
        fact
        for fact in world.facts
        if fact.subject_id is None or fact.subject_id not in removed_ids
    )
    fact_ids = {fact.id for fact in facts}
    knowledge = tuple(
        entry
        for entry in world.knowledge
        if entry.actor_id not in removed_ids and entry.fact_id in fact_ids
    )
    return WorldState(
        entities=entities,
        links=links,
        facts=facts,
        knowledge=knowledge,
        goals=world.goals,
        scene_location_ids=world.scene_location_ids,
    )


_ACTOR_KINDS = {EntityKind.CHARACTER, EntityKind.CREATURE, EntityKind.FACTION}


def _with_decision(entity: WorldEntity, decision: CharacterDecision | None) -> WorldEntity:
    if decision is None:
        return entity
    if entity.kind in _ACTOR_KINDS:
        role = ActorRole.PLAYER if decision.role == "player" else ActorRole.NEUTRAL
        entity = replace(entity, actor=ActorProfile(role))
    if decision.description is None and decision.profile is None:
        return entity
    if entity.kind is not EntityKind.CHARACTER:
        raise ValidationError(
            "Nur eine Figur hat Beschreibung und Steckbrief vom Nutzer",
            code=InvariantCode.ENTITY_PROFILE_KIND,
            subject_id=entity.id,
        )
    # No user edit in the sense of ``edited_by_user``: every rewind keeps the
    # start of the game, and what a turn fills later must still go with it.
    profile = entity.profile
    if decision.profile is not None:
        profile = replace(decision.profile, name_settled=profile.name_settled)
    return replace(
        entity,
        description=(
            entity.description if decision.description is None else decision.description
        ),
        profile=profile,
    )


def _controlled_entity_ids(world: WorldState, control_mode: str) -> tuple[StableId, ...]:
    player_ids = tuple(
        entity.id
        for entity in world.entities
        if entity.actor is not None and entity.actor.role is ActorRole.PLAYER
    )
    if control_mode == "player":
        if len(player_ids) != 1:
            raise ValueError(
                "Der Player Mode benötigt genau einen bestätigten Spielercharakter"
            )
        return player_ids
    if control_mode == "director":
        return player_ids
    raise ValueError(f"Unbekannter Control Mode: {control_mode}")
