"""HTTP endpoints for listing, loading, starting, and playing story-game runs."""

from __future__ import annotations

from dataclasses import replace
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Path, Query, Request, status

from story_game.api.default_configuration import DEFAULT_GAME_CONFIGURATION
from story_game.api.dependencies import (
    ApiDependencies,
    get_api_dependencies,
    get_current_initiator,
)
from story_game.api.mappers import (
    game_state_to_api,
    game_to_api,
    player_input_to_api,
    proposal_to_api,
)
from story_game.api.mappers.state import main_quest_to_api, profile_from_api
from story_game.api.results import OperationFailed, unwrap
from story_game.api.schemas.runs import (
    CharacterDecisionModel,
    ConfirmRunProposalRequestModel,
    ContinuationModel,
    CountedEntryModel,
    EditCharacterRequestModel,
    GoalActionRequestModel,
    GoalCheckResultModel,
    GoalStagesRequestModel,
    ItemDecisionModel,
    MainQuestModel,
    PlayerInputModel,
    PlayTurnRequestModel,
    ProposeMainQuestRequestModel,
    ProposeRunRequestModel,
    ReplayInputRequestModel,
    RunProposalModel,
    RunSummaryListModel,
    RunSummaryModel,
    StartMainQuestRequestModel,
    SubmittedTurnModel,
    TurnResultModel,
    UpdateConfigurationRequestModel,
)
from story_game.api.schemas.state import GameDocument, GameStateModel
from story_game.application.load_continuation_options import LoadContinuationOptionsRequest
from story_game.application.load_player_input import (
    LoadOpenPlayerInputRequest,
    LoadPlayerInputRequest,
)
from story_game.application.initialization_models import ProposedStage
from story_game.application.main_quest.change_goal_stages import (
    ChangeGoalStagesRequest,
    StageEdit,
)
from story_game.application.main_quest.goal_access import GoalRequest
from story_game.application.main_quest.propose_main_quest import (
    ProposeMainQuestRequest,
)
from story_game.application.main_quest.start_main_quest import StartMainQuestRequest
from story_game.application.main_quest.remove_goal_entry import RemoveGoalEntryRequest
from story_game.application.player_input import PlayerInputStatus
from story_game.application.replay_story_input import ReplayStoryInputRequest
from story_game.application.submit_story_turn import SubmitStoryTurnRequest
from story_game.application import (
    CharacterDecision,
    ConfirmGameRunProposalRequest,
    ControllableCharacterSeed,
    ItemDecision,
    MainQuestEdit,
    PlayStoryTurnRequest,
    ProposeGameRunRequest,
    RunInitiator,
    StartPlaythroughRequest,
)
from story_game.application.game_state import (
    EditRunCharacterRequest,
    LoadGameRequest,
    ListPlayableRunsRequest,
    StoredStateInvalid,
    UpdateGameConfigurationRequest,
)
from story_game.domain import (
    EditCharacter,
    GameConfiguration,
    PromptProfile,
    StableId,
    StateRevision,
)


router = APIRouter()
runs_router = APIRouter(prefix="/api/v1/runs", tags=["runs"])


@router.get("/health", tags=["system"], summary="Check API availability")
def health(request: Request) -> dict[str, str]:
    return {"status": "ok", "version": request.app.version}


@runs_router.get(
    "",
    response_model=RunSummaryListModel,
    summary="List the caller's DRAFT templates and ACTIVE playthroughs",
)
def list_runs(
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    initiator: Annotated[RunInitiator, Depends(get_current_initiator)],
) -> RunSummaryListModel:
    summaries = unwrap(
        dependencies.operations.list_playable_runs.apply(
            ListPlayableRunsRequest(initiator.issuer, initiator.subject)
        )
    )
    return RunSummaryListModel(
        runs=[
            RunSummaryModel(
                id=summary.run_id.value,
                name=summary.name,
                status=summary.status,
                current_revision=summary.current_revision.value,
                game_role=summary.game_role,
                updated_at=summary.updated_at,
            )
            for summary in summaries
        ]
    )


@runs_router.get(
    "/{run_id}",
    response_model=GameDocument,
    summary="Load a run's current or historical state",
)
def load_run(
    run_id: Annotated[UUID, Path()],
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    initiator: Annotated[RunInitiator, Depends(get_current_initiator)],
    revision: Annotated[int | None, Query(ge=1)] = None,
) -> GameDocument:
    loaded = unwrap(
        dependencies.operations.load.apply(
            LoadGameRequest(
                StableId(run_id),
                initiator.issuer,
                initiator.subject,
                None if revision is None else StateRevision(revision),
            )
        )
    )
    open_input = unwrap(
        dependencies.turns.load_open_input.apply(
            LoadOpenPlayerInputRequest(StableId(run_id), initiator.issuer, initiator.subject)
        )
    )
    options = unwrap(
        dependencies.turns.load_continuation_options.apply(
            LoadContinuationOptionsRequest(
                StableId(run_id), initiator.issuer, initiator.subject
            )
        )
    )
    return game_to_api(loaded, open_input, options)


@runs_router.post(
    "/proposals",
    response_model=RunProposalModel,
    status_code=status.HTTP_201_CREATED,
    summary="Generate a reviewable run proposal; persists nothing",
)
def propose_run(
    payload: ProposeRunRequestModel,
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    initiator: Annotated[RunInitiator, Depends(get_current_initiator)],
) -> RunProposalModel:
    configuration = replace(
        DEFAULT_GAME_CONFIGURATION,
        language=payload.language,
        quests_enabled=payload.quests_enabled,
        prompt_profile=PromptProfile(
            genre=payload.prompt_profile.genre,
            tone=payload.prompt_profile.tone,
            prose_style=payload.prompt_profile.prose_style,
            perspective=payload.prompt_profile.perspective,
            pacing=payload.prompt_profile.pacing,
            length=payload.prompt_profile.length,
            control_mode=payload.control_mode,
            player_agency=payload.prompt_profile.player_agency,
            consequence=payload.prompt_profile.consequence,
            challenge=payload.prompt_profile.challenge,
            content_profile=payload.prompt_profile.content_profile,
        ),
    )
    validation_error = dependencies.prompt_profile_validator.validate(configuration)
    if validation_error is not None:
        raise OperationFailed(validation_error)
    controllable_characters = tuple(
        ControllableCharacterSeed(
            item.name, item.description, profile_from_api(item.profile)
        )
        for item in payload.controllable_characters
    )
    proposed = unwrap(
        dependencies.propose_run.apply(
            ProposeGameRunRequest(
                configuration=configuration,
                initial_prompt=payload.initial_prompt,
                initiator=initiator,
                controllable_characters=controllable_characters,
            )
        )
    )
    return proposal_to_api(proposed)


@runs_router.post(
    "",
    response_model=GameDocument,
    status_code=status.HTTP_201_CREATED,
    summary="Confirm a proposal into a new DRAFT scenario template",
)
def confirm_run(
    payload: ConfirmRunProposalRequestModel,
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    initiator: Annotated[RunInitiator, Depends(get_current_initiator)],
) -> GameDocument:
    created = unwrap(
        dependencies.confirm_proposal.apply(
            ConfirmGameRunProposalRequest(
                proposal_id=StableId(payload.proposal_id),
                run_name=payload.run_name,
                initiator=initiator,
                character_decisions=tuple(
                    _character_decision(item) for item in payload.character_decisions
                ),
                item_decisions=tuple(
                    _item_decision(item) for item in payload.item_decisions
                ),
                main_quest=(
                    None
                    if payload.main_quest is None
                    else MainQuestEdit(
                        payload.main_quest.title,
                        payload.main_quest.description,
                        None
                        if payload.main_quest.stages is None
                        else tuple(
                            ProposedStage(stage.text, stage.target)
                            for stage in payload.main_quest.stages
                        ),
                    )
                ),
            )
        )
    )
    return game_to_api(created)


def _character_decision(model: CharacterDecisionModel) -> CharacterDecision:
    return CharacterDecision(
        StableId(model.entity_id),
        model.role,
        model.removed,
        model.description,
        None if model.profile is None else profile_from_api(model.profile),
    )


def _item_decision(model: ItemDecisionModel) -> ItemDecision:
    return ItemDecision(StableId(model.entity_id), model.removed)


@runs_router.post(
    "/{run_id}/playthroughs",
    response_model=GameDocument,
    status_code=status.HTTP_201_CREATED,
    summary="Fork a DRAFT template into a new independent ACTIVE playthrough",
)
def start_playthrough(
    run_id: Annotated[UUID, Path()],
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    initiator: Annotated[RunInitiator, Depends(get_current_initiator)],
) -> GameDocument:
    created = unwrap(
        dependencies.start_playthrough.apply(
            StartPlaythroughRequest(StableId(run_id), initiator)
        )
    )
    return game_to_api(created)


@runs_router.patch(
    "/{run_id}/configuration",
    response_model=GameStateModel,
    summary="Replace a run's editable story-profile categories as a new revision",
)
def update_configuration(
    run_id: Annotated[UUID, Path()],
    payload: UpdateConfigurationRequestModel,
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    initiator: Annotated[RunInitiator, Depends(get_current_initiator)],
) -> GameStateModel:
    loaded = unwrap(
        dependencies.operations.load.apply(
            LoadGameRequest(StableId(run_id), initiator.issuer, initiator.subject, None)
        )
    )
    current = loaded.state.configuration
    configuration = GameConfiguration(
        language=payload.language,
        prompt_profile=replace(
            current.prompt_profile,
            genre=payload.prompt_profile.genre,
            tone=payload.prompt_profile.tone,
            prose_style=payload.prompt_profile.prose_style,
            perspective=payload.prompt_profile.perspective,
            pacing=payload.prompt_profile.pacing,
            length=payload.prompt_profile.length,
            player_agency=payload.prompt_profile.player_agency,
            consequence=payload.prompt_profile.consequence,
            challenge=payload.prompt_profile.challenge,
            content_profile=payload.prompt_profile.content_profile,
        ),
        narrative_boundaries=current.narrative_boundaries,
        prompt_package_id=current.prompt_package_id,
        prompt_package_version=current.prompt_package_version,
        quests_enabled=(
            current.quests_enabled
            if payload.quests_enabled is None
            else payload.quests_enabled
        ),
    )
    # The load above only supplies the current values; the operation checks the
    # membership itself.
    # No pre-check here (unlike propose_run): update_configuration.apply()
    # already validates via the same PromptProfileValidator before writing,
    # and there is no expensive downstream call to save by failing earlier.
    updated = unwrap(
        dependencies.operations.update_configuration.apply(
            UpdateGameConfigurationRequest(
                run_id=StableId(run_id),
                initiator=initiator,
                base_revision=StateRevision(payload.base_revision),
                configuration=configuration,
            )
        )
    )
    return game_state_to_api(updated)


@runs_router.patch(
    "/{run_id}/characters/{entity_id}",
    response_model=GameStateModel,
    summary="Change a character's name, aliases, description and profile as a new revision",
)
def edit_character(
    run_id: Annotated[UUID, Path()],
    entity_id: Annotated[UUID, Path()],
    payload: EditCharacterRequestModel,
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    initiator: Annotated[RunInitiator, Depends(get_current_initiator)],
) -> GameStateModel:
    updated = unwrap(
        dependencies.operations.edit_character.apply(
            EditRunCharacterRequest(
                run_id=StableId(run_id),
                initiator=initiator,
                base_revision=StateRevision(payload.base_revision),
                edit=EditCharacter(
                    StableId(entity_id),
                    payload.description,
                    profile_from_api(payload.profile),
                    payload.name,
                    None if payload.aliases is None else tuple(payload.aliases),
                ),
            )
        )
    )
    return game_state_to_api(updated)


@runs_router.post(
    "/{run_id}/goals/{goal_id}/abandon",
    response_model=GameStateModel,
    summary="Give up an open goal as a new revision",
)
def abandon_goal(
    run_id: Annotated[UUID, Path()],
    goal_id: Annotated[UUID, Path()],
    payload: GoalActionRequestModel,
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    initiator: Annotated[RunInitiator, Depends(get_current_initiator)],
) -> GameStateModel:
    updated = unwrap(
        dependencies.goals.abandon.apply(
            _goal_request(run_id, goal_id, payload, initiator)
        )
    )
    return game_state_to_api(updated)


@runs_router.post(
    "/{run_id}/goals/{goal_id}/reopen",
    response_model=GameStateModel,
    summary="Make an ended goal open again as a new revision",
)
def reopen_goal(
    run_id: Annotated[UUID, Path()],
    goal_id: Annotated[UUID, Path()],
    payload: GoalActionRequestModel,
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    initiator: Annotated[RunInitiator, Depends(get_current_initiator)],
) -> GameStateModel:
    updated = unwrap(
        dependencies.goals.reopen.apply(
            _goal_request(run_id, goal_id, payload, initiator)
        )
    )
    return game_state_to_api(updated)


@runs_router.post(
    "/{run_id}/goals/{goal_id}/check",
    response_model=GoalCheckResultModel,
    summary="Ask the model again whether the open quest has ended",
)
def check_goal(
    run_id: Annotated[UUID, Path()],
    goal_id: Annotated[UUID, Path()],
    payload: GoalActionRequestModel,
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    initiator: Annotated[RunInitiator, Depends(get_current_initiator)],
) -> GoalCheckResultModel:
    checked = unwrap(
        dependencies.goals.recheck.apply(
            _goal_request(run_id, goal_id, payload, initiator)
        )
    )
    return GoalCheckResultModel(
        outcome=checked.outcome.value,
        quote=checked.quote,
        counted=[
            CountedEntryModel(
                stage=item.stage, name=item.name, turn=item.turn, quote=item.quote
            )
            for item in checked.counted
        ],
        game_state=game_state_to_api(checked.state),
    )


@runs_router.post(
    "/{run_id}/goals/{goal_id}/stages",
    response_model=GameStateModel,
    summary="Replace the stages of an open goal as a new revision",
)
def change_goal_stages(
    run_id: Annotated[UUID, Path()],
    goal_id: Annotated[UUID, Path()],
    payload: GoalStagesRequestModel,
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    initiator: Annotated[RunInitiator, Depends(get_current_initiator)],
) -> GameStateModel:
    updated = unwrap(
        dependencies.goals.change_stages.apply(
            ChangeGoalStagesRequest(
                StableId(run_id),
                initiator,
                StableId(goal_id),
                StateRevision(payload.base_revision),
                tuple(
                    StageEdit(stage.text, stage.target, stage.keeps)
                    for stage in payload.stages
                ),
            )
        )
    )
    return game_state_to_api(updated)


@runs_router.post(
    "/{run_id}/goals/{goal_id}/stages/{stage}/entries/{entry}/remove",
    response_model=GameStateModel,
    summary="Remove one counted entry of an open goal as a new revision",
)
def remove_goal_entry(
    run_id: Annotated[UUID, Path()],
    goal_id: Annotated[UUID, Path()],
    stage: Annotated[int, Path(ge=0)],
    entry: Annotated[int, Path(ge=0)],
    payload: GoalActionRequestModel,
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    initiator: Annotated[RunInitiator, Depends(get_current_initiator)],
) -> GameStateModel:
    updated = unwrap(
        dependencies.goals.remove_entry.apply(
            RemoveGoalEntryRequest(
                StableId(run_id),
                initiator,
                StableId(goal_id),
                StateRevision(payload.base_revision),
                stage,
                entry,
            )
        )
    )
    return game_state_to_api(updated)


def _goal_request(
    run_id: UUID,
    goal_id: UUID,
    payload: GoalActionRequestModel,
    initiator: RunInitiator,
) -> GoalRequest:
    return GoalRequest(
        StableId(run_id),
        initiator,
        StableId(goal_id),
        StateRevision(payload.base_revision),
    )


@runs_router.post(
    "/{run_id}/main-quest/proposals",
    response_model=MainQuestModel,
    summary="Ask the model for a new main quest; nothing is stored",
)
def propose_main_quest(
    run_id: Annotated[UUID, Path()],
    payload: ProposeMainQuestRequestModel,
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    initiator: Annotated[RunInitiator, Depends(get_current_initiator)],
) -> MainQuestModel:
    proposed = unwrap(
        dependencies.goals.propose.apply(
            ProposeMainQuestRequest(
                StableId(run_id),
                initiator,
                StateRevision(payload.base_revision),
                tuple(payload.rejected_titles),
            )
        )
    )
    return main_quest_to_api(proposed)


@runs_router.post(
    "/{run_id}/main-quest",
    response_model=GameStateModel,
    summary="Start a new main quest as a new revision",
)
def start_main_quest(
    run_id: Annotated[UUID, Path()],
    payload: StartMainQuestRequestModel,
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    initiator: Annotated[RunInitiator, Depends(get_current_initiator)],
) -> GameStateModel:
    updated = unwrap(
        dependencies.goals.start.apply(
            StartMainQuestRequest(
                StableId(run_id),
                initiator,
                StateRevision(payload.base_revision),
                payload.title,
                payload.description,
                tuple(
                    ProposedStage(stage.text, stage.target) for stage in payload.stages
                ),
            )
        )
    )
    return game_state_to_api(updated)


@runs_router.post(
    "/{run_id}/turns",
    response_model=SubmittedTurnModel,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Accept a player input and play its turn in the background",
)
def play_turn(
    run_id: Annotated[UUID, Path()],
    payload: PlayTurnRequestModel,
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    initiator: Annotated[RunInitiator, Depends(get_current_initiator)],
) -> SubmittedTurnModel:
    turns = dependencies.turns
    stored = unwrap(
        turns.submit.apply(
            SubmitStoryTurnRequest(StableId(run_id), initiator, payload.player_input)
        )
    )
    turns.runner.submit(PlayStoryTurnRequest(StableId(run_id), initiator, stored.input_id))
    return SubmittedTurnModel(input_id=stored.input_id.value)


@runs_router.post(
    "/{run_id}/inputs/{input_id}/replay",
    response_model=SubmittedTurnModel,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Rewind the run to before a stored input and re-narrate it in the background",
)
def replay_input(
    run_id: Annotated[UUID, Path()],
    input_id: Annotated[UUID, Path()],
    payload: ReplayInputRequestModel,
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    initiator: Annotated[RunInitiator, Depends(get_current_initiator)],
) -> SubmittedTurnModel:
    turns = dependencies.turns
    stored = unwrap(
        turns.replay.apply(
            ReplayStoryInputRequest(
                StableId(run_id), initiator, StableId(input_id), payload.player_input
            )
        )
    )
    # The rewind and the input are committed by now; only then the turn starts.
    turns.runner.submit(PlayStoryTurnRequest(StableId(run_id), initiator, stored.input_id))
    return SubmittedTurnModel(input_id=stored.input_id.value)


@runs_router.get(
    "/{run_id}/inputs/{input_id}",
    response_model=PlayerInputModel,
    summary="Read the status of a stored player input and, once done, its turn",
)
def load_input(
    run_id: Annotated[UUID, Path()],
    input_id: Annotated[UUID, Path()],
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    initiator: Annotated[RunInitiator, Depends(get_current_initiator)],
) -> PlayerInputModel:
    turns = dependencies.turns
    stored = unwrap(
        turns.load_input.apply(
            LoadPlayerInputRequest(
                StableId(run_id), initiator.issuer, initiator.subject, StableId(input_id)
            )
        )
    )
    summary = player_input_to_api(stored)
    result: TurnResultModel | None = None
    if stored.status is PlayerInputStatus.DONE:
        loaded = unwrap(
            dependencies.operations.load.apply(
                LoadGameRequest(StableId(run_id), initiator.issuer, initiator.subject)
            )
        )
        turn = next(
            (item for item in loaded.state.story.turns if item.id == stored.turn_id), None
        )
        if turn is None:
            raise OperationFailed(
                StoredStateInvalid("Der Zug der erledigten Eingabe fehlt im Spielstand.")
            )
        transient = turns.runner.result(stored.input_id)
        result = TurnResultModel(
            state=game_state_to_api(loaded.state),
            continuation=ContinuationModel(
                narration=turn.narration,
                options=[] if transient is None else list(transient.continuation_options),
            ),
            proposed_change_count=0 if transient is None else transient.proposed_change_count,
            summary_failed=transient is not None
            and transient.summary_failure_message is not None,
            summary_failure_message=(
                None if transient is None else transient.summary_failure_message
            ),
        )
    return PlayerInputModel(**summary.model_dump(), result=result)


router.include_router(runs_router)
