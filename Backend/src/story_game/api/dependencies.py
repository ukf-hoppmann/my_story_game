"""FastAPI dependencies exposing application contracts, not infrastructure."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status

from story_game.application.authentication import (
    AuthenticationOperations,
    ResolveSessionRequest,
    VerifiedCaller,
)
from story_game.application import (
    ConfirmGameRunProposal,
    ProposeGameRun,
    RunInitiator,
    StartPlaythrough,
)
from story_game.application.diagnostics_reporting import ReportFrontendError
from story_game.application.game_state import GameStateOperations, PromptProfileValidator
from story_game.application.interrupt_pending_turns import InterruptPendingTurns
from story_game.application.load_continuation_options import LoadContinuationOptions
from story_game.application.load_player_input import LoadOpenPlayerInput, LoadPlayerInput
from story_game.application.main_quest.operations import GoalOperations
from story_game.application.llm import PromptPackageCatalog
from story_game.application.model_settings import ModelSettingsOperations
from story_game.application.prompt_management import PromptManagementOperations
from story_game.application.prompt_sets import PromptSetOperations
from story_game.application.image_accounts import ImageAccountOperations
from story_game.application.image_catalog import ImageCatalogOperations
from story_game.application.scene_image import SceneImageOperations
from story_game.application.scene_image_automation import SceneImageAutomationOperations
from story_game.application.replay_story_input import ReplayStoryInput
from story_game.application.submit_story_turn import SubmitStoryTurn
from story_game.application.story_summary import StorySummaryOperations
from story_game.application.turn_schedule import TurnScheduleOperations
from story_game.application.world_tracking import WorldTrackingOperations

from .background_turns import BackgroundTurnRunner
from .results import unwrap

ADMIN_ROLE = "admin"
"""Role that unlocks the settings endpoints."""

SESSION_COOKIE = "story_game_session"

_READING_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


@dataclass(frozen=True, slots=True)
class TurnOperations:
    """Submitting or replaying a turn, running it in the background and reading its input."""

    submit: SubmitStoryTurn
    replay: ReplayStoryInput
    runner: BackgroundTurnRunner
    load_input: LoadPlayerInput
    load_open_input: LoadOpenPlayerInput
    load_continuation_options: LoadContinuationOptions
    interrupt_pending: InterruptPendingTurns | None = None
    """Run once at API start; ``None`` in tests that do not exercise it."""


@dataclass(frozen=True, slots=True)
class ApiDependencies:
    """Application-facing dependencies required by the HTTP adapter."""

    operations: GameStateOperations
    propose_run: ProposeGameRun
    confirm_proposal: ConfirmGameRunProposal
    turns: TurnOperations
    start_playthrough: StartPlaythrough
    prompt_catalog: PromptPackageCatalog
    prompt_profile_validator: PromptProfileValidator
    report_frontend_error: ReportFrontendError
    goals: GoalOperations
    scene_images: SceneImageOperations | None = None
    """``None`` when the scene-image feature is disabled by configuration."""
    model_settings: ModelSettingsOperations | None = None
    """Set by the composition root; ``None`` only in tests that never reach the admin routes."""
    prompt_management: PromptManagementOperations | None = None
    """Set by the composition root; ``None`` only in tests that never reach the admin routes."""
    prompt_sets: PromptSetOperations | None = None
    """Set by the composition root; ``None`` in tests that never reach the prompt-set routes."""
    world_tracking: WorldTrackingOperations | None = None
    story_summary: StorySummaryOperations | None = None
    turn_schedule: TurnScheduleOperations | None = None
    """Set by the composition root; ``None`` in tests that never read the switch."""
    scene_image_automation: SceneImageAutomationOperations | None = None
    """Set by the composition root; ``None`` in tests that never read the setting."""
    image_catalog: ImageCatalogOperations | None = None
    """Set by the composition root; ``None`` in tests that never reach the admin routes."""
    authentication: AuthenticationOperations | None = None
    """Set by the composition root; ``None`` only in tests that override the caller."""
    image_accounts: ImageAccountOperations | None = None
    """``None`` when the scene-image feature is disabled by configuration."""


def get_api_dependencies(request: Request) -> ApiDependencies:
    """Resolve the application contracts installed by the app lifespan."""
    dependencies = getattr(request.app.state, "api_dependencies", None)
    if not isinstance(dependencies, ApiDependencies):
        raise RuntimeError("Die API-Abhängigkeiten wurden nicht initialisiert")
    return dependencies


def get_authentication(
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
) -> AuthenticationOperations:
    if dependencies.authentication is None:
        raise RuntimeError("Die Anmeldung wurde nicht initialisiert")
    return dependencies.authentication


def require_own_origin(request: Request) -> None:
    """Refuse a writing request that another site made the browser send.

    The session cookie is sent along by the browser itself, so its presence
    alone does not show that our frontend wanted the request.
    """
    if request.method in _READING_METHODS:
        return
    settings = request.app.state.api_settings
    if request.headers.get("Origin") not in settings.cors_allowed_origins:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Die Anfrage kommt nicht von einer erlaubten Adresse",
        )


def get_verified_caller(
    request: Request,
    authentication: Annotated[AuthenticationOperations, Depends(get_authentication)],
) -> VerifiedCaller:
    """Resolve the caller's identity and roles from the session cookie; 401 without a session."""
    caller = unwrap(
        authentication.resolve_session.apply(
            ResolveSessionRequest(request.cookies.get(SESSION_COOKIE))
        )
    )
    require_own_origin(request)
    return caller


def get_current_initiator(
    caller: Annotated[VerifiedCaller, Depends(get_verified_caller)],
) -> RunInitiator:
    """Resolve the caller's identity from the session.

    Every router depends on this one function for identity. Tests that don't
    want a session override this dependency via ``app.dependency_overrides``.
    """
    return caller.initiator


def require_admin(
    caller: Annotated[VerifiedCaller, Depends(get_verified_caller)],
) -> VerifiedCaller:
    """Like ``get_current_initiator``, but only for callers holding ``ADMIN_ROLE``.

    The backend is the only enforcement point; the frontend merely hides the
    settings entry for callers without the role.
    """
    if ADMIN_ROLE not in caller.roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Für diese Aktion ist die Rolle admin erforderlich",
        )
    return caller
