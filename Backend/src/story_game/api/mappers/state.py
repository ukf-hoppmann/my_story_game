"""Translate complete API documents without leaking transport types inward."""

from __future__ import annotations

from dataclasses import replace

from story_game.application.initialization_models import ProposedMainQuest
from story_game.api.schemas.common import (
    ActorProfileModel,
    CharacterProfileModel,
    ConditionModel,
    EntityLinkModel,
    FactModel,
    GameConfigurationModel,
    GameRunMemberModel,
    GameRunModel,
    GoalModel,
    GoalStageEntryModel,
    GoalStageModel,
    KnowledgeEntryModel,
    PlayerInputErrorModel,
    PlayerInputSummaryModel,
    PromptProfileModel,
    StoredCharacterProfileModel,
    StoryInitializationModel,
    StorySummarySegmentModel,
    StoryTurnModel,
    VisibilityModel,
    WorldEntityModel,
    WorldRuleModel,
)
from story_game.api.schemas.runs import (
    ContinuationModel,
    MainQuestModel,
    MainQuestStageModel,
    RunProposalModel,
)
from story_game.api.schemas.state import (
    GameDocument,
    GameStateModel,
    StoryStateModel,
    WorldStateModel,
)
from story_game.application.game_models import GameRunProposal, LoadedGame
from story_game.application.player_input import PlayerInput
from story_game.domain import (
    PROFILE_TEXT_FIELDS,
    ActorProfile,
    CharacterProfile,
    Condition,
    EntityKind,
    EntityLink,
    Fact,
    GameConfiguration,
    GameRun,
    GameRunMember,
    GameState,
    Goal,
    GoalStage,
    GoalStageEntry,
    KnowledgeEntry,
    PromptProfile,
    StableId,
    StateRevision,
    StoryInitialization,
    StorySequence,
    StoryState,
    StorySummarySegment,
    StoryTurn,
    Visibility,
    WorldEntity,
    WorldRule,
    WorldState,
)


def game_from_api(document: GameDocument) -> LoadedGame:
    run_model = document.game_run
    state_model = document.game_state
    run = GameRun(
        StableId(run_model.id),
        run_model.name,
        run_model.status,
        StateRevision(run_model.current_revision),
        tuple(
            GameRunMember(
                member.issuer,
                member.subject,
                member.game_role,
                tuple(StableId(item) for item in member.controlled_entity_ids),
            )
            for member in run_model.members
        ),
        run_model.created_at,
        run_model.updated_at,
    )
    state = GameState(
        StableId(state_model.run_id),
        StateRevision(state_model.revision),
        _configuration_from_api(state_model.configuration),
        _world_from_api(state_model.world),
        _story_from_api(state_model.story),
    )
    return LoadedGame(run, state)


def game_to_api(
    game: LoadedGame,
    open_input: PlayerInput | None = None,
    continuation_options: tuple[str, ...] = (),
) -> GameDocument:
    run = game.run
    return GameDocument(
        game_run=GameRunModel(
            id=run.id.value,
            name=run.name,
            status=run.status,
            current_revision=run.current_revision.value,
            members=[
                GameRunMemberModel(
                    issuer=member.issuer,
                    subject=member.subject,
                    game_role=member.game_role,
                    controlled_entity_ids=[
                        item.value for item in member.controlled_entity_ids
                    ],
                )
                for member in run.members
            ],
            created_at=run.created_at,
            updated_at=run.updated_at,
        ),
        game_state=game_state_to_api(game.state),
        open_input=None if open_input is None else player_input_to_api(open_input),
        continuation_options=list(continuation_options),
    )


def player_input_to_api(item: PlayerInput) -> PlayerInputSummaryModel:
    return PlayerInputSummaryModel(
        input_id=item.input_id.value,
        text=item.text,
        status=item.status.value,
        error=(
            None
            if item.failure is None
            else PlayerInputErrorModel(
                kind=item.failure.kind,
                message=item.failure.message,
                timeout_seconds=item.failure.timeout_seconds,
            )
        ),
        created_at=item.created_at,
    )


def proposal_to_api(proposal: GameRunProposal) -> RunProposalModel:
    initialization = proposal.story_state.initialization
    assert initialization is not None, (
        "A GameRunProposal is only ever built from a successful "
        "story-initialization result, which always carries an opening narration."
    )
    return RunProposalModel(
        proposal_id=proposal.proposal_id.value,
        continuation=ContinuationModel(
            narration=initialization.narration,
            options=list(proposal.continuation_options),
        ),
        world=_world_to_api(proposal.world_state),
        suggested_player_entity_ids=[
            entity_id.value for entity_id in proposal.suggested_player_entity_ids
        ],
        suggested_title=proposal.suggested_title,
        main_quest=(
            None
            if proposal.main_quest is None
            else main_quest_to_api(proposal.main_quest)
        ),
    )


def main_quest_to_api(quest: ProposedMainQuest) -> MainQuestModel:
    return MainQuestModel(
        title=quest.title,
        description=quest.description,
        stages=[
            MainQuestStageModel(text=stage.text, target=stage.target)
            for stage in quest.stages
        ],
    )


def game_state_to_api(state: GameState) -> GameStateModel:
    return GameStateModel(
        run_id=state.run_id.value,
        revision=state.revision.value,
        configuration=_configuration_to_api(state.configuration),
        world=_world_to_api(state.world),
        story=_story_to_api(state.story),
    )


def _configuration_from_api(model: GameConfigurationModel) -> GameConfiguration:
    return GameConfiguration(
        language=model.language,
        prompt_profile=PromptProfile(
            genre=model.prompt_profile.genre,
            tone=model.prompt_profile.tone,
            prose_style=model.prompt_profile.prose_style,
            perspective=model.prompt_profile.perspective,
            pacing=model.prompt_profile.pacing,
            length=model.prompt_profile.length,
            control_mode=model.prompt_profile.control_mode,
            player_agency=model.prompt_profile.player_agency,
            consequence=model.prompt_profile.consequence,
            challenge=model.prompt_profile.challenge,
            content_profile=model.prompt_profile.content_profile,
        ),
        narrative_boundaries=tuple(model.narrative_boundaries),
        prompt_package_id=model.prompt_package_id,
        prompt_package_version=model.prompt_package_version,
        quests_enabled=model.quests_enabled,
    )


def _configuration_to_api(value: GameConfiguration) -> GameConfigurationModel:
    return GameConfigurationModel(
        language=value.language,
        prompt_profile=PromptProfileModel(
            genre=value.prompt_profile.genre,
            tone=value.prompt_profile.tone,
            prose_style=value.prompt_profile.prose_style,
            perspective=value.prompt_profile.perspective,
            pacing=value.prompt_profile.pacing,
            length=value.prompt_profile.length,
            control_mode=value.prompt_profile.control_mode,
            player_agency=value.prompt_profile.player_agency,
            consequence=value.prompt_profile.consequence,
            challenge=value.prompt_profile.challenge,
            content_profile=value.prompt_profile.content_profile,
        ),
        narrative_boundaries=list(value.narrative_boundaries),
        prompt_package_id=value.prompt_package_id,
        prompt_package_version=value.prompt_package_version,
        quests_enabled=value.quests_enabled,
    )


def _visibility_from_api(model: VisibilityModel) -> Visibility:
    return Visibility(
        model.scope,
        None if model.actor_id is None else StableId(model.actor_id),
    )


def _visibility_to_api(value: Visibility) -> VisibilityModel:
    return VisibilityModel(
        scope=value.scope,
        actor_id=None if value.actor_id is None else value.actor_id.value,
    )


def _sequence_from_api(value: int | None) -> StorySequence | None:
    return None if value is None else StorySequence(value)


def _sequence_to_api(sequence: StorySequence | None) -> int | None:
    return None if sequence is None else sequence.value


def profile_from_api(model: CharacterProfileModel) -> CharacterProfile:
    return CharacterProfile(
        gender=model.gender or None,
        **{name: getattr(model, name) for name in PROFILE_TEXT_FIELDS},
    )


def _stored_profile_from_api(
    model: StoredCharacterProfileModel | None,
) -> CharacterProfile:
    if model is None:
        return CharacterProfile()
    return replace(
        profile_from_api(model),
        edited_by_user=model.edited_by_user,
        name_settled=model.name_settled,
    )


def _profile_to_api(entity: WorldEntity) -> StoredCharacterProfileModel | None:
    if entity.kind is not EntityKind.CHARACTER:
        return None
    profile = entity.profile
    return StoredCharacterProfileModel(
        gender=profile.gender or "",
        edited_by_user=profile.edited_by_user,
        name_settled=profile.name_settled,
        **{name: getattr(profile, name) for name in PROFILE_TEXT_FIELDS},
    )


def _world_from_api(model: WorldStateModel) -> WorldState:
    return WorldState(
        entities=tuple(
            WorldEntity(
                StableId(item.id),
                item.kind,
                item.label,
                item.description,
                None if item.actor is None else ActorProfile(item.actor.role),
                tuple(Condition(value.name, value.description) for value in item.conditions),
                tuple(item.aliases),
                _sequence_from_api(item.inactive_at),
                _stored_profile_from_api(item.profile),
            )
            for item in model.entities
        ),
        links=tuple(
            EntityLink(
                StableId(item.id),
                StableId(item.source_id),
                StableId(item.target_id),
                item.kind,
                _visibility_from_api(item.visibility),
                item.quantity,
                item.description,
            )
            for item in model.links
        ),
        facts=tuple(
            Fact(
                id=StableId(item.id),
                statement=item.statement,
                visibility=_visibility_from_api(item.visibility),
                subject_id=(
                    None if item.subject_id is None else StableId(item.subject_id)
                ),
                inactive_at=_sequence_from_api(item.inactive_at),
                lifetime=item.lifetime,
            )
            for item in model.facts
        ),
        knowledge=tuple(
            KnowledgeEntry(
                StableId(item.actor_id),
                StableId(item.fact_id),
                StorySequence(item.learned_at),
                None
                if item.forgotten_at is None
                else StorySequence(item.forgotten_at),
            )
            for item in model.knowledge
        ),
        rules=tuple(
            WorldRule(
                id=StableId(item.id),
                statement=item.statement,
                visibility=_visibility_from_api(item.visibility),
            )
            for item in model.rules
        ),
        goals=tuple(
            Goal(
                StableId(item.id),
                item.kind,
                item.title,
                item.description,
                item.status,
                tuple(StableId(reference) for reference in item.owner_entity_ids),
                None if item.started_at is None else StorySequence(item.started_at),
                None if item.ended_at is None else StorySequence(item.ended_at),
                tuple(
                    GoalStage(
                        stage.text,
                        stage.target,
                        tuple(
                            GoalStageEntry(entry.name, StorySequence(entry.counted_at))
                            for entry in stage.entries
                        ),
                    )
                    for stage in item.stages
                ),
            )
            for item in model.goals
        ),
        scene_location_ids=tuple(
            StableId(reference) for reference in model.scene_location_ids
        ),
    )


def _world_to_api(world: WorldState) -> WorldStateModel:
    return WorldStateModel(
        entities=[
            WorldEntityModel(
                id=item.id.value,
                kind=item.kind,
                label=item.label,
                description=item.description,
                actor=(
                    None if item.actor is None else ActorProfileModel(role=item.actor.role)
                ),
                conditions=[
                    ConditionModel(name=value.name, description=value.description)
                    for value in item.conditions
                ],
                aliases=list(item.aliases),
                inactive_at=_sequence_to_api(item.inactive_at),
                profile=_profile_to_api(item),
            )
            for item in world.entities
        ],
        links=[
            EntityLinkModel(
                id=item.id.value,
                source_id=item.source_id.value,
                target_id=item.target_id.value,
                kind=item.kind,
                visibility=_visibility_to_api(item.visibility),
                quantity=item.quantity,
                description=item.description,
            )
            for item in world.links
        ],
        facts=[
            FactModel(
                id=item.id.value,
                statement=item.statement,
                visibility=_visibility_to_api(item.visibility),
                subject_id=None if item.subject_id is None else item.subject_id.value,
                inactive_at=_sequence_to_api(item.inactive_at),
                lifetime=item.lifetime,
            )
            for item in world.facts
        ],
        knowledge=[
            KnowledgeEntryModel(
                actor_id=item.actor_id.value,
                fact_id=item.fact_id.value,
                learned_at=item.learned_at.value,
                forgotten_at=(
                    None if item.forgotten_at is None else item.forgotten_at.value
                ),
            )
            for item in world.knowledge
        ],
        rules=[
            WorldRuleModel(
                id=item.id.value,
                statement=item.statement,
                visibility=_visibility_to_api(item.visibility),
            )
            for item in world.rules
        ],
        goals=[
            GoalModel(
                id=item.id.value,
                kind=item.kind,
                title=item.title,
                description=item.description,
                status=item.status,
                owner_entity_ids=[reference.value for reference in item.owner_entity_ids],
                started_at=None if item.started_at is None else item.started_at.value,
                ended_at=None if item.ended_at is None else item.ended_at.value,
                stages=[
                    GoalStageModel(
                        text=stage.text,
                        target=stage.target,
                        entries=[
                            GoalStageEntryModel(
                                name=entry.name, counted_at=entry.counted_at.value
                            )
                            for entry in stage.entries
                        ],
                    )
                    for stage in item.stages
                ],
            )
            for item in world.goals
        ],
        scene_location_ids=[
            reference.value for reference in world.scene_location_ids
        ],
    )


def _story_from_api(model: StoryStateModel) -> StoryState:
    return StoryState(
        turns=tuple(
            StoryTurn(
                StableId(item.id),
                StorySequence(item.sequence),
                item.player_input,
                item.narration,
                StateRevision(item.based_on_revision),
                StateRevision(item.resulting_revision),
                item.completed_at,
                None if item.input_id is None else StableId(item.input_id),
            )
            for item in model.turns
        ),
        summaries=tuple(
            StorySummarySegment(
                StorySequence(item.from_sequence),
                StorySequence(item.through_sequence),
                item.text,
                StateRevision(item.based_on_revision),
            )
            for item in model.summaries
        ),
        current_turn_sequence=model.current_turn_sequence,
        initialization=(
            None
            if model.initialization is None
            else StoryInitialization(
                model.initialization.prompt,
                model.initialization.narration,
                model.initialization.completed_at,
            )
        ),
    )


def _story_to_api(story: StoryState) -> StoryStateModel:
    return StoryStateModel(
        turns=[
            StoryTurnModel(
                id=item.id.value,
                sequence=item.sequence.value,
                player_input=item.player_input,
                narration=item.narration,
                based_on_revision=item.based_on_revision.value,
                resulting_revision=item.resulting_revision.value,
                completed_at=item.completed_at,
                input_id=None if item.input_id is None else item.input_id.value,
            )
            for item in story.turns
        ],
        summaries=[
            StorySummarySegmentModel(
                from_sequence=item.from_sequence.value,
                through_sequence=item.through_sequence.value,
                text=item.text,
                based_on_revision=item.based_on_revision.value,
            )
            for item in story.summaries
        ],
        current_turn_sequence=story.current_turn_sequence,
        initialization=(
            None
            if story.initialization is None
            else StoryInitializationModel(
                prompt=story.initialization.prompt,
                narration=story.initialization.narration,
                completed_at=story.initialization.completed_at,
            )
        ),
    )
