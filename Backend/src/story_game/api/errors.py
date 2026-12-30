"""HTTP error mapping at the outermost application boundary."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from story_game.api.results import OperationFailed
from story_game.application.authentication import AuthenticationError, AuthenticationErrorKind
from story_game.application.diagnostics_reporting import ReportFrontendErrorRejected
from story_game.application.game_state import (
    RunAccessDenied,
    RunConflict,
    RunTurnInProgress,
    RunNotFound,
    InvalidPromptPackageReference,
    InvalidPromptSelection,
    PromptPackageConfigurationInvalid,
    StateRejected,
    StateStoreUnavailable,
    StoredStateInvalid,
)
from story_game.application.main_quest.errors import GoalError, GoalErrorKind
from story_game.application.initialization_errors import (
    StoryInitializationError,
    StoryInitializationErrorKind,
)
from story_game.application.image_accounts import ImageAccountError, ImageAccountErrorKind
from story_game.application.image_catalog import (
    ImageCatalogError,
    ImageCatalogErrorKind,
    ImageSettingError,
    ImageSettingErrorKind,
)
from story_game.application.model_settings import ModelSettingsError, ModelSettingsErrorKind
from story_game.application.prompt_sets import PromptSetError, PromptSetErrorKind
from story_game.application.prompt_management import (
    PromptManagementError,
    PromptManagementErrorKind,
)
from story_game.application.scene_image import SceneImageError, SceneImageErrorKind
from story_game.application.scene_image_automation import (
    SceneImageAutomationError,
    SceneImageAutomationErrorKind,
)
from story_game.application.story_summary import StorySummaryError, StorySummaryErrorKind
from story_game.application.turn_schedule import TurnScheduleError, TurnScheduleErrorKind
from story_game.application.world_tracking import WorldTrackingError, WorldTrackingErrorKind
from story_game.application.start_playthrough_errors import (
    PlaythroughError,
    PlaythroughErrorKind,
)
from story_game.application.story_turn_context_errors import ContextSelectionError
from story_game.application.rewind_story_to_input import RewindError, RewindErrorKind
from story_game.application.story_turn_errors import StoryTurnError, StoryTurnErrorKind
from story_game.domain.errors import DomainError, RevisionConflictError

_AUTHENTICATION_STATUS: dict[AuthenticationErrorKind, tuple[int, str]] = {
    AuthenticationErrorKind.NOT_SIGNED_IN: (401, "unauthorized"),
    AuthenticationErrorKind.LOGIN_REJECTED: (401, "unauthorized"),
    AuthenticationErrorKind.PROVIDER_UNAVAILABLE: (503, "identity_provider_unavailable"),
    AuthenticationErrorKind.STORE_UNAVAILABLE: (503, "persistence_unavailable"),
}
_STORY_INIT_STATUS: dict[StoryInitializationErrorKind, tuple[int, str]] = {
    StoryInitializationErrorKind.INVALID_CONFIGURATION: (
        500,
        "story_configuration_invalid",
    ),
    StoryInitializationErrorKind.MISSING_PLAYER_CHARACTER: (
        422,
        "invalid_player_character_seed",
    ),
    StoryInitializationErrorKind.DUPLICATE_CONTROLLABLE_CHARACTER: (
        422,
        "invalid_player_character_seed",
    ),
    StoryInitializationErrorKind.MODEL_FAILURE: (502, "story_model_unavailable"),
    StoryInitializationErrorKind.INVALID_MODEL_RESPONSE: (
        502,
        "story_model_unavailable",
    ),
    StoryInitializationErrorKind.INVALID_CANDIDATE_REFERENCE: (
        500,
        "story_initialization_inconsistent",
    ),
    StoryInitializationErrorKind.DOMAIN_REJECTION: (422, "domain_validation_failed"),
}

_STORY_TURN_STATUS: dict[StoryTurnErrorKind, tuple[int, str]] = {
    StoryTurnErrorKind.INVALID_CONFIGURATION: (500, "story_configuration_invalid"),
    StoryTurnErrorKind.MODEL_FAILURE: (502, "story_model_unavailable"),
    StoryTurnErrorKind.MODEL_TIMEOUT: (502, "story_model_unavailable"),
    StoryTurnErrorKind.INVALID_MODEL_RESPONSE: (502, "story_model_unavailable"),
    StoryTurnErrorKind.INVALID_CANDIDATE_REFERENCE: (500, "story_turn_inconsistent"),
    StoryTurnErrorKind.DOMAIN_REJECTION: (422, "domain_validation_failed"),
    StoryTurnErrorKind.UNKNOWN_MEMBER: (403, "not_a_run_member"),
    StoryTurnErrorKind.RUN_NOT_ACTIVE: (409, "run_not_active"),
    StoryTurnErrorKind.TURN_IN_PROGRESS: (409, "turn_in_progress"),
}

_GOAL_STATUS: dict[GoalErrorKind, tuple[int, str]] = {
    GoalErrorKind.GOAL_NOT_FOUND: (404, "goal_not_found"),
    GoalErrorKind.QUESTS_DISABLED: (409, "quests_disabled"),
    GoalErrorKind.GOAL_NOT_OPEN: (409, "goal_not_open"),
    GoalErrorKind.GOAL_NOT_ENDED: (409, "goal_not_ended"),
    GoalErrorKind.MAIN_QUEST_ALREADY_OPEN: (409, "main_quest_already_open"),
    GoalErrorKind.WORLD_TRACKING_DISABLED: (409, "world_tracking_disabled"),
    GoalErrorKind.NOTHING_TO_CHECK: (409, "goal_nothing_to_check"),
    GoalErrorKind.GOAL_STAGES_INVALID: (422, "goal_stages_invalid"),
    GoalErrorKind.GOAL_STAGES_COMPLETE: (409, "goal_stages_complete"),
    GoalErrorKind.GOAL_ENTRY_NOT_FOUND: (404, "goal_entry_not_found"),
}

_REWIND_STATUS: dict[RewindErrorKind, tuple[int, str]] = {
    RewindErrorKind.REWIND_MULTIPLAYER: (409, "rewind_multiplayer"),
    RewindErrorKind.TURN_IN_PROGRESS: (409, "turn_in_progress"),
    RewindErrorKind.INPUT_NOT_FOUND: (404, "input_not_found"),
}

_PLAYTHROUGH_STATUS: dict[PlaythroughErrorKind, tuple[int, str]] = {
    PlaythroughErrorKind.SOURCE_NOT_DRAFT: (409, "playthrough_source_not_draft"),
}


_SCENE_IMAGE_STATUS: dict[SceneImageErrorKind, tuple[int, str]] = {
    SceneImageErrorKind.DISABLED: (409, "scene_image_disabled"),
    SceneImageErrorKind.NO_STORY: (422, "scene_image_no_story"),
    SceneImageErrorKind.NOT_FOUND: (404, "not_found"),
    SceneImageErrorKind.IN_PROGRESS: (409, "scene_image_in_progress"),
    SceneImageErrorKind.INVALID_OPTIONS: (422, "scene_image_invalid_options"),
    SceneImageErrorKind.ACCESS_DENIED: (403, "not_a_run_member"),
    SceneImageErrorKind.STORE_UNAVAILABLE: (503, "persistence_unavailable"),
    SceneImageErrorKind.PROMPT_FAILED: (502, "scene_image_failed"),
    SceneImageErrorKind.RENDER_FAILED: (502, "scene_image_failed"),
    SceneImageErrorKind.CONFIGURATION: (500, "scene_image_configuration_invalid"),
}

_PROMPT_MANAGEMENT_STATUS: dict[PromptManagementErrorKind, tuple[int, str]] = {
    PromptManagementErrorKind.NOT_FOUND: (404, "not_found"),
    PromptManagementErrorKind.INVALID_TEXT: (422, "invalid_prompt_text"),
    PromptManagementErrorKind.INVALID_OPTION: (422, "invalid_prompt_option"),
    PromptManagementErrorKind.ALREADY_EXISTS: (409, "prompt_option_exists"),
    PromptManagementErrorKind.NOT_REMOVABLE: (409, "prompt_option_not_removable"),
    PromptManagementErrorKind.NOT_ARCHIVED: (409, "prompt_option_not_archived"),
    PromptManagementErrorKind.IN_USE: (409, "prompt_option_in_use"),
    PromptManagementErrorKind.SOURCE_UNAVAILABLE: (500, "prompt_source_unavailable"),
    PromptManagementErrorKind.STORE_UNAVAILABLE: (503, "persistence_unavailable"),
}

_MODEL_SETTINGS_STATUS: dict[ModelSettingsErrorKind, tuple[int, str]] = {
    ModelSettingsErrorKind.NOT_FOUND: (404, "not_found"),
    ModelSettingsErrorKind.INVALID_MODEL: (422, "invalid_model_selection"),
    ModelSettingsErrorKind.INVALID_OPTIONS: (422, "invalid_generation_options"),
    ModelSettingsErrorKind.SOURCE_UNAVAILABLE: (500, "model_catalog_unavailable"),
    ModelSettingsErrorKind.STORE_UNAVAILABLE: (503, "persistence_unavailable"),
}

_PROMPT_SET_STATUS: dict[PromptSetErrorKind, tuple[int, str]] = {
    PromptSetErrorKind.NOT_FOUND: (404, "not_found"),
    PromptSetErrorKind.STORE_UNAVAILABLE: (503, "persistence_unavailable"),
}

_IMAGE_CATALOG_STATUS: dict[ImageCatalogErrorKind, tuple[int, str]] = {
    ImageCatalogErrorKind.INVALID_DOCUMENT: (422, "invalid_image_catalog"),
    ImageCatalogErrorKind.STORE_UNAVAILABLE: (503, "persistence_unavailable"),
}

_IMAGE_ACCOUNT_STATUS: dict[ImageAccountErrorKind, tuple[int, str]] = {
    ImageAccountErrorKind.UNKNOWN_ACCOUNT: (422, "image_account_unknown"),
    ImageAccountErrorKind.ACCOUNTS_UNREADABLE: (500, "image_accounts_unreadable"),
    ImageAccountErrorKind.STORE_UNAVAILABLE: (503, "persistence_unavailable"),
    ImageAccountErrorKind.INVALID_ACCOUNT: (422, "image_account_invalid"),
    ImageAccountErrorKind.KEY_MISSING: (409, "image_account_key_missing"),
}

_WORLD_TRACKING_STATUS: dict[WorldTrackingErrorKind, tuple[int, str]] = {
    WorldTrackingErrorKind.STORE_UNAVAILABLE: (503, "persistence_unavailable"),
}

_STORY_SUMMARY_STATUS: dict[StorySummaryErrorKind, tuple[int, str]] = {
    StorySummaryErrorKind.INVALID_INTERVAL: (422, "story_summary_invalid_interval"),
    StorySummaryErrorKind.STORE_UNAVAILABLE: (503, "persistence_unavailable"),
}

_TURN_SCHEDULE_STATUS: dict[TurnScheduleErrorKind, tuple[int, str]] = {
    TurnScheduleErrorKind.INVALID_MAX_PARALLEL_CALLS: (
        422,
        "turn_schedule_invalid_max_parallel_calls",
    ),
    TurnScheduleErrorKind.STORE_UNAVAILABLE: (503, "persistence_unavailable"),
}

_SCENE_IMAGE_AUTOMATION_STATUS: dict[SceneImageAutomationErrorKind, tuple[int, str]] = {
    SceneImageAutomationErrorKind.INVALID_EVERY_TURNS: (
        422,
        "scene_image_automation_invalid_every_turns",
    ),
    SceneImageAutomationErrorKind.STORE_UNAVAILABLE: (503, "persistence_unavailable"),
}


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(OperationFailed, _operation_failed)
    app.add_exception_handler(RevisionConflictError, _conflict)
    app.add_exception_handler(DomainError, _domain_error)
    app.add_exception_handler(HTTPException, _http_exception)


async def _operation_failed(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, OperationFailed)
    error = exc.error
    if isinstance(error, RunNotFound):
        return _error_response(404, "not_found", error.detail)
    if isinstance(error, RunConflict):
        return _error_response(409, "revision_conflict", error.detail)
    if isinstance(error, RunTurnInProgress):
        return _error_response(409, "turn_in_progress", error.detail)
    if isinstance(error, RunAccessDenied):
        return _error_response(403, "not_a_run_member", error.detail)
    if isinstance(error, StateRejected):
        return _error_response(422, "domain_validation_failed", error.detail)
    if isinstance(error, InvalidPromptSelection):
        return _error_response(
            422,
            "invalid_prompt_selection",
            error.detail,
            category=error.category,
            option_id=error.option_id,
        )
    if isinstance(error, InvalidPromptPackageReference):
        return _error_response(422, "invalid_prompt_package_reference", error.detail)
    if isinstance(error, PromptPackageConfigurationInvalid):
        return _error_response(500, "prompt_package_configuration_invalid", error.detail)
    if isinstance(error, StoredStateInvalid):
        return _error_response(500, "persistence_consistency_failed", error.detail)
    if isinstance(error, StateStoreUnavailable):
        return _error_response(503, "persistence_unavailable", error.detail)
    if isinstance(error, StoryInitializationError):
        status_code, code = _STORY_INIT_STATUS[error.kind]
        return _error_response(status_code, code, error.message)
    if isinstance(error, StoryTurnError):
        status_code, code = _STORY_TURN_STATUS[error.kind]
        return _error_response(status_code, code, error.message)
    if isinstance(error, GoalError):
        status_code, code = _GOAL_STATUS[error.kind]
        return _error_response(status_code, code, error.message)
    if isinstance(error, RewindError):
        status_code, code = _REWIND_STATUS[error.kind]
        return _error_response(status_code, code, error.message)
    if isinstance(error, ContextSelectionError):
        return _error_response(500, "story_turn_inconsistent", error.message)
    if isinstance(error, PlaythroughError):
        status_code, code = _PLAYTHROUGH_STATUS[error.kind]
        return _error_response(status_code, code, error.message)
    if isinstance(error, SceneImageError):
        status_code, code = _SCENE_IMAGE_STATUS[error.kind]
        return _error_response(status_code, code, error.message)
    if isinstance(error, ModelSettingsError):
        status_code, code = _MODEL_SETTINGS_STATUS[error.kind]
        return _error_response(status_code, code, error.message)
    if isinstance(error, PromptSetError):
        status_code, code = _PROMPT_SET_STATUS[error.kind]
        return _error_response(status_code, code, error.message)
    if isinstance(error, ImageCatalogError):
        status_code, code = _IMAGE_CATALOG_STATUS[error.kind]
        return _error_response(status_code, code, error.message)
    if isinstance(error, ImageAccountError):
        status_code, code = _IMAGE_ACCOUNT_STATUS[error.kind]
        return _error_response(status_code, code, error.message)
    if isinstance(error, ImageSettingError):
        if error.kind is ImageSettingErrorKind.STORE_UNAVAILABLE:
            return _error_response(503, "persistence_unavailable", error.message)
        return _error_response(422, f"image_setting_{error.kind.value}", error.message)
    if isinstance(error, WorldTrackingError):
        status_code, code = _WORLD_TRACKING_STATUS[error.kind]
        return _error_response(status_code, code, error.message)
    if isinstance(error, StorySummaryError):
        status_code, code = _STORY_SUMMARY_STATUS[error.kind]
        return _error_response(status_code, code, error.message)
    if isinstance(error, TurnScheduleError):
        status_code, code = _TURN_SCHEDULE_STATUS[error.kind]
        return _error_response(status_code, code, error.message)
    if isinstance(error, SceneImageAutomationError):
        status_code, code = _SCENE_IMAGE_AUTOMATION_STATUS[error.kind]
        return _error_response(status_code, code, error.message)
    if isinstance(error, PromptManagementError):
        status_code, code = _PROMPT_MANAGEMENT_STATUS[error.kind]
        return _error_response(status_code, code, error.message)
    if isinstance(error, AuthenticationError):
        status_code, code = _AUTHENTICATION_STATUS[error.kind]
        return _error_response(status_code, code, error.message)
    if isinstance(error, ReportFrontendErrorRejected):
        return _error_response(400, "invalid_frontend_error_report", error.detail)
    raise exc


async def _http_exception(request: Request, exc: Exception) -> JSONResponse:
    """Keep the ``{error, detail}`` envelope for framework-raised HTTP errors.

    Mostly ``require_own_origin`` and ``require_admin`` (HTTP 403) plus the prompt-profile catalog endpoint's fixed-package lookup
    (HTTP 500, no ``.apply()`` call involved) — everything else goes
    through the typed ``OperationFailed``/``DomainError`` paths above. Any
    other status here (e.g. Starlette's own 404/405) falls back to a
    generic code.
    """
    assert isinstance(exc, HTTPException)
    code = {401: "unauthorized", 403: "forbidden"}.get(exc.status_code, "http_error")
    return _error_response(exc.status_code, code, exc.detail)


async def _conflict(request: Request, exc: Exception) -> JSONResponse:
    return _error_response(409, "revision_conflict", exc)


async def _domain_error(request: Request, exc: Exception) -> JSONResponse:
    return _error_response(422, "domain_validation_failed", exc)


def _error_response(
    status_code: int, error_type: str, detail: Exception | str, **context: str
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": error_type,
            "detail": str(detail),
            **context,
        },
    )
