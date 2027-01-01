"""FastAPI composition root for the story-game run/turn API."""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe
from uuid import uuid4

import httpx

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from story_game.api.access_log import hide_login_answer_in_access_log
from story_game.api.background_turns import BackgroundTurnRunner
from story_game.api.dependencies import APP_ORIGIN, ApiDependencies, TurnOperations
from story_game.api.request_context import RequestContextMiddleware
from story_game.api.routers.authentication import CALLBACK_PATH
from story_game.application import (
    ConfirmGameRunProposal,
    Failure,
    GenerateStory,
    PlayStoryTurn,
    ProposeGameRun,
    StartPlaythrough,
    SummarizeStory,
)
from story_game.application.authentication import (
    AuthenticationOperations,
    CompleteLogin,
    EndSession,
    RedeemLoginHandover,
    ResolveSession,
    SessionLifetime,
    StartLogin,
)
from story_game.application.world_approval.approve_initial_world import (
    build_approve_initial_world,
)
from story_game.application.world_approval.derive_fact_visibility import (
    DeriveFactVisibility,
)
from story_game.application.world_approval.approve_story_turn_changes import (
    build_approve_story_turn_changes,
)
from story_game.application.extract_story_turn_changes import (
    ExtractStoryTurnChanges,
    build_extract_story_turn_changes,
)
from story_game.application.initialize_story import build_initialize_story
from story_game.application.main_quest.abandon_goal import AbandonGoal
from story_game.application.main_quest.change_goal_stages import ChangeGoalStages
from story_game.application.main_quest.remove_goal_entry import RemoveGoalEntry
from story_game.application.main_quest.check_main_quest import CheckMainQuest
from story_game.application.main_quest.recheck_main_quest import RecheckMainQuest
from story_game.application.world_approval.approve_goals import ApproveGoals
from story_game.application.main_quest.follow_main_quest import build_follow_main_quest
from story_game.application.world_tidying.tidy_world import build_tidy_world
from story_game.application.main_quest.operations import GoalOperations
from story_game.application.main_quest.derive_main_quest import DeriveMainQuest
from story_game.application.main_quest.draft_main_quest import DraftMainQuest
from story_game.application.select_always_included import SelectAlwaysIncluded
from story_game.application.main_quest.propose_main_quest import ProposeMainQuest
from story_game.application.main_quest.start_main_quest import StartMainQuest
from story_game.application.main_quest.reopen_goal import ReopenGoal
from story_game.application.execute_story_turn import ExecuteStoryTurn
from story_game.application.interrupt_pending_turns import (
    InterruptPendingTurns,
    InterruptPendingTurnsRequest,
)
from story_game.application.load_continuation_options import LoadContinuationOptions
from story_game.application.load_player_input import LoadOpenPlayerInput, LoadPlayerInput
from story_game.application.replay_story_input import ReplayStoryInput
from story_game.application.rewind_story_to_input import RewindStoryToInput
from story_game.application.submit_story_turn import SubmitStoryTurn
from story_game.application.game_state import (
    CommitCompletedTurn,
    CreateGameRun,
    GameStateOperations,
    ListPlayableRuns,
    LoadGame,
    EditRunCharacter,
    UpdateGameConfiguration,
    PromptProfileValidator,
)
from story_game.application.llm import (
    GenerationConfigurationResolver,
    PromptPackageCatalog,
    CompactImagePromptResolver,
    ExtractionPromptSelectionResolver,
    SceneImageGenreStyleResolver,
    SceneImagePromptResolver,
    MainQuestCheckPort,
    WorldTidyPort,
    WorldTidyPromptResolver,
    MainQuestDerivationPort,
    MainQuestPromptResolver,
    StoryInitializationPromptResolver,
    StoryPromptSelectionResolver,
    SummaryPromptSelectionResolver,
)
from story_game.application.diagnostics import DiagnosticsLog
from story_game.application.diagnostics_reporting import ReportFrontendError
from story_game.application.model_settings import (
    ApplyModelToAllTasks,
    ListModelSettingHistory,
    ListModelSettings,
    ManagedGenerationConfigurationResolver,
    ModelSettingsOperations,
    ResetModelSettings,
    SeedModelSettings,
    SeedModelSettingsRequest,
    UpdateModelSetting,
)
from story_game.application.prompt_sets import (
    ActiveSetPackageSource,
    ActiveSetPromptReader,
    ActiveSetPromptWriter,
    ListPromptSets,
    PromptSetOperations,
    PromptSetSeedSource,
    SelectPromptSet,
)
from story_game.application.prompt_management import (
    CreatePromptOption,
    ListCustomPromptOptions,
    ListPromptEntries,
    ListPromptHistory,
    PromptManagementOperations,
    PromptOptionUsage,
    PromptPackageSource,
    PromptVersionReader,
    PromptVersionWriter,
    RemovePromptOptions,
    RestorePromptOption,
    PurgePromptOption,
    ListArchivedPromptOptions,
    ArchivePromptOption,
    ResetPromptText,
    SeedPromptPackages,
    SeedPromptPackagesRequest,
    UpdatePromptText,
)
from story_game.application.diagnostics import ImageAccountImportFailed
from story_game.application.image_accounts import (
    CheckImageAccount,
    CreateImageAccount,
    GetImageAccounts,
    ImportFileImageAccounts,
    ImportFileImageAccountsRequest,
    ImageAccountOperations,
    SelectImageAccount,
    UpdateImageAccount,
)
from story_game.application.image_catalog import (
    GetImageGenerationSetting,
    ImageCatalogOperations,
    ImportImageCatalog,
    ListImageCatalog,
    ListImageGenerationSettingHistory,
    UpdateImageGenerationSetting,
)
from story_game.application.scene_image import (
    CompactImagePrompt,
    ComposeImagePrompt,
    ArchiveSceneImage,
    GenerateSceneImage,
    ListSceneImages,
    LoadSceneImage,
    LoadSceneImageContent,
    ReadSceneImageCapabilities,
    RenderImage,
    ResolveImageGenerationPlan,
    SceneImageDefaults,
    SceneImageOperations,
    WriteDetailedImagePrompt,
)
from story_game.application.scene_image.request_scene_image import (
    build_request_scene_image,
)
from story_game.application.scene_image_automation import (
    GetSceneImageAutomation,
    SceneImageAutomationOperations,
    SetSceneImageAutomation,
)
from story_game.application.story_summary import (
    GetStorySummarySetting,
    SetStorySummarySetting,
    StoredSummaryPolicy,
    StorySummaryOperations,
    SummaryPolicy,
)
from story_game.application.turn_schedule import (
    GetTurnSchedule,
    SetTurnSchedule,
    StoredTurnSchedulePolicy,
    TurnScheduleOperations,
    TurnSchedulePolicy,
)
from story_game.application.world_tracking import (
    GetWorldTracking,
    SetWorldTracking,
    StoredWorldTrackingPolicy,
    WorldTrackingOperations,
    WorldTrackingPolicy,
)
from story_game.domain import StableId
from story_game.application.story_initialization import GenerateInitialStoryState
from story_game.application.story_turn_context import build_story_turn_context_selection
from story_game.application.story_turn_context_models import SelectionBudget
from story_game.infrastructure.auth import (
    OidcClientSettings,
    OidcIdentityProvider,
    provider_profile,
)
from story_game.infrastructure.configuration import (
    ModalAccount,
    SceneImageSettings,
    TomlAppConfigurationLoader,
    load_modal_accounts,
    load_secret_key,
    TomlModelSettingsSource,
    TomlLlmConfigurationLoader,
)
from story_game.infrastructure.diagnostics import RouterDiagnosticsLog
from story_game.infrastructure.llm import FilePromptPackageCatalog, FilePromptSetCatalog
from story_game.infrastructure.llm.gemini import gemini_settings
from story_game.infrastructure.llm.groq import groq_settings
from story_game.infrastructure.llm.lmstudio import lmstudio_settings
from story_game.infrastructure.configuration.image_catalog import TomlImageCatalogParser
from story_game.infrastructure.image import (
    ModalAccountProbe,
    ModalAccountVault,
    ModalFileAccountImport,
    merge_accounts,
    ModalImageAccountDirectory,
    ModalSceneImageRenderer,
)
from story_game.infrastructure.llm.openai_compatible import (
    OpenAiCompatibleClient,
    OpenAiCompatibleSettings,
)
from story_game.infrastructure.llm.openai_compatible.providers import (
    ChatProvider,
    adapters_by_provider,
)
from story_game.infrastructure.llm.openai_compatible.world_tidy_adapter import (
    OpenAiCompatibleWorldTidyAdapter,
)
from story_game.infrastructure.llm.openai_compatible.main_quest_adapters import (
    OpenAiCompatibleMainQuestCheckAdapter,
    OpenAiCompatibleMainQuestDerivationAdapter,
)
from story_game.infrastructure.llm.openai_compatible.scene_image_adapters import (
    OpenAiCompatibleCompactImagePromptAdapter,
    OpenAiCompatibleSceneImagePromptAdapter,
)
from story_game.infrastructure.llm.openai_compatible.story_generation_adapter import (
    OpenAiCompatibleStoryGenerationAdapter,
)
from story_game.infrastructure.llm.openai_compatible.story_initialization_adapter import (
    OpenAiCompatibleStoryInitializationAdapter,
)
from story_game.infrastructure.llm.openai_compatible.summary_adapter import (
    OpenAiCompatibleStorySummaryAdapter,
)
from story_game.infrastructure.llm.openai_compatible.turn_extraction_adapter import (
    OpenAiCompatibleTurnExtractionAdapter,
)
from story_game.infrastructure.llm.provider_router import (
    RoutingCompactImagePromptAdapter,
    RoutingMainQuestCheckAdapter,
    RoutingWorldTidyAdapter,
    RoutingMainQuestDerivationAdapter,
    RoutingSceneImagePromptAdapter,
    RoutingStoryGenerationAdapter,
    RoutingStoryInitializationAdapter,
    RoutingStorySummaryAdapter,
    RoutingTurnExtractionAdapter,
)
from story_game.infrastructure.configuration.app_config import resolve_logging_settings
from story_game.utils.logging.profiles import build_log_router
from story_game.utils.logging.router import LogRouter
from story_game.utils.logging.settings import LoggingSettings
from story_game.infrastructure.persistence.in_memory_proposal_store import (
    InMemoryProposalStore,
)
from story_game.infrastructure.persistence.postgres import (
    DbPromptPackageCatalog,
    PostgresAuthenticationStore,
    PostgresConnectionFactory,
    PostgresGameStore,
    PostgresImageAccountSelectionStore,
    PostgresSealedAccountStore,
    PostgresImageCatalogStore,
    PostgresImageGenerationSettingStore,
    PostgresModelSettingsStore,
    PostgresPlayerInputStore,
    PostgresActivePromptSetStore,
    PostgresPromptOptionUsage,
    PostgresPromptStore,
    PostgresSceneImageAutomationStore,
    PostgresSceneImageStore,
    PostgresSchemaMigrator,
    PostgresStorySummarySettingStore,
    PostgresTurnScheduleStore,
    PostgresWorldTrackingStore,
)

from .config import ApiSettings
from .default_configuration import DEFAULT_GAME_CONFIGURATION
from .errors import register_error_handlers
from .routers import router

__all__ = ["DEFAULT_GAME_CONFIGURATION", "create_app", "app"]


def create_app(
    dependencies: ApiDependencies | None = None,
    settings: ApiSettings | None = None,
    logging_settings: LoggingSettings | None = None,
) -> FastAPI:
    resolved_settings = settings or ApiSettings.from_environment()
    resolved_logging_settings = logging_settings or resolve_logging_settings(
        resolved_settings.config_path
    )
    log_router = build_log_router(resolved_logging_settings)
    diagnostics = RouterDiagnosticsLog(log_router)

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        resolved = dependencies
        owns_dependencies = resolved is None
        llm_clients: _LlmClients | None = None
        modal_renderer: ModalSceneImageRenderer | None = None
        auth_client: httpx.Client | None = None
        hide_login_answer_in_access_log()
        if resolved is None:
            auth_client = httpx.Client()
            identity_provider = _build_identity_provider(resolved_settings, auth_client)
            connections = PostgresConnectionFactory(resolved_settings.postgres_dsn)
            if resolved_settings.auto_migrate:
                PostgresSchemaMigrator(connections).migrate()
            store = PostgresGameStore(connections)
            prompt_store = PostgresPromptStore(connections)
            _seed_prompts(resolved_settings, prompt_store)
            # Prompt sets (removable test feature): seed the shipped sets and let
            # every prompt reader/writer below work on the active one.
            _seed_prompt_sets(resolved_settings, prompt_store)
            active_set = PostgresActivePromptSetStore(connections)
            prompt_sets = FilePromptSetCatalog(resolved_settings.prompt_root)
            scoped_reader = ActiveSetPromptReader(prompt_store, active_set)
            scoped_writer = ActiveSetPromptWriter(prompt_store, prompt_store, active_set)
            prompt_catalog = DbPromptPackageCatalog(scoped_reader)
            model_store = PostgresModelSettingsStore(connections)
            model_source = TomlModelSettingsSource(resolved_settings.llm_config_path)
            _seed_model_settings(model_source, model_store)
            generation_config = ManagedGenerationConfigurationResolver(model_store, model_source)
            proposal_store = InMemoryProposalStore()
            world_tracking_store = PostgresWorldTrackingStore(connections)
            world_tracking_policy = StoredWorldTrackingPolicy(world_tracking_store, diagnostics)
            story_summary_store = PostgresStorySummarySettingStore(connections)
            default_summary_interval = (
                TomlAppConfigurationLoader()
                .load_story_summary(resolved_settings.config_path)
                .interval
            )
            summary_policy = StoredSummaryPolicy(
                story_summary_store, default_summary_interval, diagnostics
            )
            turn_schedule_store = PostgresTurnScheduleStore(connections)
            turn_schedule_policy = StoredTurnSchedulePolicy(
                turn_schedule_store, diagnostics
            )
            image_catalog_store = PostgresImageCatalogStore(connections)
            image_setting_store = PostgresImageGenerationSettingStore(connections)
            llm_clients = _build_llm_clients(resolved_settings, router=log_router)
            scene_image_settings = TomlAppConfigurationLoader().load_scene_image(
                resolved_settings.config_path
            )
            scene_images = None
            image_accounts = None
            if scene_image_settings.enabled:
                account_vault = ModalAccountVault(
                    PostgresSealedAccountStore(connections),
                    lambda: load_secret_key(resolved_settings.config_path),
                )
                _import_file_image_accounts(
                    scene_image_settings,
                    resolved_settings.config_path,
                    account_vault,
                    diagnostics,
                )
                load_accounts = _modal_accounts_loader(
                    scene_image_settings, resolved_settings.config_path, account_vault
                )
                modal_renderer = _build_modal_renderer(scene_image_settings, load_accounts)
                account_directory = ModalImageAccountDirectory(load_accounts)
                account_store = PostgresImageAccountSelectionStore(connections)
                image_accounts = _compose_image_accounts(
                    account_directory,
                    account_store,
                    account_vault,
                    ModalAccountProbe(load_accounts, httpx.Client()),
                )
                scene_images = _compose_scene_images(
                    store,
                    PostgresSceneImageStore(connections),
                    image_setting_store,
                    image_catalog_store,
                    account_directory,
                    account_store,
                    modal_renderer,
                    scene_image_settings,
                    resolved_settings,
                    prompt_catalog,
                    generation_config,
                    llm_clients,
                    diagnostics,
                )
            scene_image_automation_store = PostgresSceneImageAutomationStore(connections)
            input_store = PostgresPlayerInputStore(connections)
            turn_operations = _compose_turn_operations(
                store,
                input_store,
                resolved_settings,
                prompt_catalog,
                generation_config,
                llm_clients,
                world_tracking_policy,
                summary_policy,
                turn_schedule_policy,
                diagnostics,
            )
            resolved = ApiDependencies(
                authentication=_compose_authentication(
                    identity_provider,
                    PostgresAuthenticationStore(connections),
                    resolved_settings,
                    diagnostics,
                ),
                operations=_compose_game_state_operations(
                    store, prompt_catalog, diagnostics
                ),
                goals=_compose_goal_operations(
                    store,
                    input_store,
                    resolved_settings,
                    prompt_catalog,
                    generation_config,
                    llm_clients,
                    world_tracking_policy,
                    diagnostics,
                ),
                propose_run=_compose_propose_game_run(
                    proposal_store,
                    resolved_settings,
                    prompt_catalog,
                    generation_config,
                    llm_clients,
                    turn_schedule_policy,
                    diagnostics,
                ),
                confirm_proposal=_compose_confirm_game_run_proposal(
                    store, proposal_store, prompt_catalog, diagnostics
                ),
                turns=turn_operations,
                start_playthrough=_compose_start_playthrough(
                    store, prompt_catalog, diagnostics
                ),
                prompt_catalog=prompt_catalog,
                prompt_profile_validator=PromptProfileValidator(prompt_catalog),
                report_frontend_error=_compose_report_frontend_error(diagnostics),
                scene_images=scene_images,
                prompt_management=_compose_prompt_management(
                    ActiveSetPackageSource(
                        FilePromptPackageCatalog(resolved_settings.prompt_root),
                        prompt_sets,
                        active_set,
                    ),
                    scoped_reader,
                    scoped_writer,
                    PostgresPromptOptionUsage(connections),
                ),
                prompt_sets=_compose_prompt_sets(prompt_sets, prompt_store, active_set),
                model_settings=_compose_model_settings(model_source, model_store),
                image_catalog=_compose_image_catalog(image_catalog_store, image_setting_store),
                image_accounts=image_accounts,
                world_tracking=_compose_world_tracking(world_tracking_store),
                story_summary=_compose_story_summary(
                    story_summary_store, default_summary_interval
                ),
                turn_schedule=_compose_turn_schedule(turn_schedule_store),
                scene_image_automation=_compose_scene_image_automation(
                    scene_image_automation_store
                ),
            )
        interrupted = (
            None
            if resolved.turns.interrupt_pending is None
            else resolved.turns.interrupt_pending.apply(InterruptPendingTurnsRequest())
        )
        if isinstance(interrupted, Failure):
            # Fatal like the prompt seeding: a run stuck on a pending input
            # that no thread is working on could never play again.
            raise RuntimeError(
                f"Laufende Eingaben konnten nicht abgebrochen werden: {interrupted.error}"
            )
        application.state.api_dependencies = resolved
        application.state.api_settings = resolved_settings
        try:
            yield
        finally:
            if owns_dependencies:
                resolved.turns.runner.shutdown(wait=False)
            if llm_clients is not None:
                for transport in llm_clients.transports:
                    transport.close()
            if modal_renderer is not None:
                modal_renderer.close()
            if auth_client is not None:
                auth_client.close()

    application = FastAPI(
        title=resolved_settings.title,
        version=resolved_settings.version,
        description="API for creating, listing, and playing story-game runs.",
        lifespan=lifespan,
    )
    application.add_middleware(
        CORSMiddleware,
        # The app's origin may read the API, but is not one of the website's:
        # writing requests that rely on the cookie stay refused from there.
        allow_origins=[*resolved_settings.cors_allowed_origins, APP_ORIGIN],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.add_middleware(RequestContextMiddleware)
    application.include_router(router)
    register_error_handlers(application)
    return application


def _build_identity_provider(
    settings: ApiSettings, http_client: httpx.Client
) -> OidcIdentityProvider:
    if settings.auth_client_secret is None:
        raise RuntimeError(
            "STORY_GAME_AUTH_CLIENT_SECRET fehlt: ohne das Secret des Clients "
            "kann sich niemand anmelden."
        )
    return OidcIdentityProvider(
        provider_profile(settings.auth_provider),
        OidcClientSettings(
            issuer=settings.auth_issuer,
            internal_url=settings.auth_internal_url,
            client_id=settings.auth_client_id,
            client_secret=settings.auth_client_secret,
            login_callback_url=f"{settings.public_url}{CALLBACK_PATH}",
            after_logout_url=f"{settings.frontend_url}/",
        ),
        http_client,
    )


def _compose_authentication(
    provider: OidcIdentityProvider,
    store: PostgresAuthenticationStore,
    settings: ApiSettings,
    diagnostics: DiagnosticsLog,
) -> AuthenticationOperations:
    lifetime = SessionLifetime(
        idle=timedelta(minutes=settings.session_idle_minutes),
        maximum=timedelta(hours=settings.session_max_hours),
        app_idle=timedelta(days=settings.app_session_idle_days),
    )

    def now() -> datetime:
        return datetime.now(UTC)

    def new_secret() -> str:
        return token_urlsafe(48)

    return AuthenticationOperations(
        start_login=StartLogin(provider, store, new_secret, now, diagnostics),
        complete_login=CompleteLogin(
            provider, store, store, store, lifetime, new_secret, now, diagnostics
        ),
        redeem_handover=RedeemLoginHandover(
            store, store, lifetime, new_secret, now, diagnostics
        ),
        resolve_session=ResolveSession(store, lifetime, now),
        end_session=EndSession(provider, store),
    )


def _seed_prompts(settings: ApiSettings, prompt_store: PostgresPromptStore) -> None:
    """Bring the database up to date with the shipped TOML prompt packages.

    Missing entries are imported and never edited ones are renewed when the
    files changed; prompts edited in the UI stay. A failure is fatal: without
    prompts no story can be generated.
    """
    result = SeedPromptPackages(
        FilePromptPackageCatalog(settings.prompt_root),
        prompt_store,
        prompt_store,
        StableId.new,
        lambda: datetime.now(UTC),
    ).apply(SeedPromptPackagesRequest())
    if isinstance(result, Failure):
        raise RuntimeError(f"Die Prompts konnten nicht initialisiert werden: {result.error.message}")


def _seed_prompt_sets(settings: ApiSettings, prompt_store: PostgresPromptStore) -> None:
    """Bring the database up to date with the shipped prompt sets (same rules as the prompts)."""
    result = SeedPromptPackages(
        PromptSetSeedSource(FilePromptSetCatalog(settings.prompt_root)),
        prompt_store,
        prompt_store,
        StableId.new,
        lambda: datetime.now(UTC),
    ).apply(SeedPromptPackagesRequest())
    if isinstance(result, Failure):
        raise RuntimeError(
            f"Die Prompt-Sätze konnten nicht initialisiert werden: {result.error.message}"
        )


def _seed_model_settings(
    source: TomlModelSettingsSource, model_store: PostgresModelSettingsStore
) -> None:
    """Bring the database up to date with the task models of llm.toml.

    Tasks without a setting get one, and settings never edited in the UI follow
    the file; a choice made in the UI stays. A failure is fatal: without a
    model setting no task can be generated.
    """
    result = SeedModelSettings(
        source, model_store, model_store, StableId.new, lambda: datetime.now(UTC)
    ).apply(SeedModelSettingsRequest())
    if isinstance(result, Failure):
        raise RuntimeError(
            f"Die Modelleinstellungen konnten nicht initialisiert werden: {result.error.message}"
        )


def _compose_model_settings(
    source: TomlModelSettingsSource, model_store: PostgresModelSettingsStore
) -> ModelSettingsOperations:
    clock = lambda: datetime.now(UTC)  # noqa: E731
    return ModelSettingsOperations(
        overview=ListModelSettings(model_store, source),
        history=ListModelSettingHistory(model_store),
        update=UpdateModelSetting(model_store, model_store, source, StableId.new, clock),
        reset=ResetModelSettings(source, model_store, model_store, StableId.new, clock),
        apply_all=ApplyModelToAllTasks(model_store, model_store, source, StableId.new, clock),
    )


def _compose_prompt_sets(
    catalog: FilePromptSetCatalog,
    prompt_store: PostgresPromptStore,
    active_set: PostgresActivePromptSetStore,
) -> PromptSetOperations:
    return PromptSetOperations(
        list=ListPromptSets(catalog, prompt_store, active_set),
        select=SelectPromptSet(catalog, prompt_store, active_set),
    )


def _compose_image_catalog(
    catalog_store: PostgresImageCatalogStore,
    setting_store: PostgresImageGenerationSettingStore,
) -> ImageCatalogOperations:
    clock = lambda: datetime.now(UTC)  # noqa: E731
    return ImageCatalogOperations(
        import_catalog=ImportImageCatalog(TomlImageCatalogParser(), catalog_store, now=clock),
        list=ListImageCatalog(catalog_store),
        get_setting=GetImageGenerationSetting(setting_store),
        update_setting=UpdateImageGenerationSetting(
            catalog_store, setting_store, setting_store, StableId.new, clock
        ),
        setting_history=ListImageGenerationSettingHistory(setting_store),
    )


def _compose_image_accounts(
    directory: ModalImageAccountDirectory,
    store: PostgresImageAccountSelectionStore,
    vault: ModalAccountVault,
    probe: ModalAccountProbe,
) -> ImageAccountOperations:
    return ImageAccountOperations(
        get=GetImageAccounts(directory, store, can_edit=vault.is_ready),
        select=SelectImageAccount(directory, store, can_edit=vault.is_ready),
        create=CreateImageAccount(
            vault, directory, store, probe, new_id=lambda: f"ui-{uuid4().hex}"
        ),
        update=UpdateImageAccount(vault, directory, store, probe),
        check=CheckImageAccount(directory, probe),
    )


def _compose_world_tracking(store: PostgresWorldTrackingStore) -> WorldTrackingOperations:
    return WorldTrackingOperations(
        get=GetWorldTracking(store),
        set=SetWorldTracking(store),
    )


def _compose_story_summary(
    store: PostgresStorySummarySettingStore, default_interval: int
) -> StorySummaryOperations:
    return StorySummaryOperations(
        get=GetStorySummarySetting(store, default_interval),
        set=SetStorySummarySetting(store),
    )


def _compose_turn_schedule(store: PostgresTurnScheduleStore) -> TurnScheduleOperations:
    return TurnScheduleOperations(
        get=GetTurnSchedule(store),
        set=SetTurnSchedule(store),
    )


def _compose_scene_image_automation(
    store: PostgresSceneImageAutomationStore,
) -> SceneImageAutomationOperations:
    return SceneImageAutomationOperations(
        get=GetSceneImageAutomation(store),
        set=SetSceneImageAutomation(store),
    )


def _compose_prompt_management(
    source: PromptPackageSource,
    reader: PromptVersionReader,
    writer: PromptVersionWriter,
    option_usage: PromptOptionUsage,
) -> PromptManagementOperations:
    clock = lambda: datetime.now(UTC)  # noqa: E731
    archive = ArchivePromptOption(source, reader, writer, option_usage)
    purge = PurgePromptOption(reader, writer)
    archived = ListArchivedPromptOptions(reader)
    return PromptManagementOperations(
        entries=ListPromptEntries(reader),
        history=ListPromptHistory(reader),
        update=UpdatePromptText(reader, writer, StableId.new, clock),
        reset=ResetPromptText(source, reader, writer, StableId.new, clock),
        create_option=CreatePromptOption(reader, writer, StableId.new, clock),
        custom_options=ListCustomPromptOptions(source, reader),
        archive_option=archive,
        restore_option=RestorePromptOption(reader, writer),
        purge_option=purge,
        archived_options=archived,
        remove_options=RemovePromptOptions(
            archive, purge, ListCustomPromptOptions(source, reader), archived
        ),
    )


def _compose_game_state_operations(
    store: PostgresGameStore,
    catalog: PromptPackageCatalog,
    diagnostics: DiagnosticsLog,
) -> GameStateOperations:
    validator = PromptProfileValidator(catalog)
    return GameStateOperations(
        create=CreateGameRun(store, validator),
        load=LoadGame(store, store),
        update_configuration=UpdateGameConfiguration(store, store, validator),
        edit_character=EditRunCharacter(store, store),
        commit_turn=CommitCompletedTurn(store, store, diagnostics),
        list_playable_runs=ListPlayableRuns(store),
    )


def _compose_goal_operations(
    store: PostgresGameStore,
    inputs: PostgresPlayerInputStore,
    settings: ApiSettings,
    catalog: PromptPackageCatalog,
    generation_config: GenerationConfigurationResolver,
    clients: _LlmClients,
    world_tracking: WorldTrackingPolicy,
    diagnostics: DiagnosticsLog,
) -> GoalOperations:
    summary_settings = TomlAppConfigurationLoader().load_story_summary(
        settings.config_path
    )
    return GoalOperations(
        abandon=AbandonGoal(store, store, store),
        reopen=ReopenGoal(store, store, store),
        change_stages=ChangeGoalStages(store, store, store),
        remove_entry=RemoveGoalEntry(store, store, store),
        recheck=RecheckMainQuest(
            store,
            store,
            store,
            inputs,
            world_tracking,
            CheckMainQuest(
                MainQuestPromptResolver(catalog),
                generation_config,
                _main_quest_check_port(clients),
                diagnostics,
            ),
            ApproveGoals(diagnostics=diagnostics),
        ),
        propose=ProposeMainQuest(
            store,
            store,
            inputs,
            world_tracking,
            SelectAlwaysIncluded(),
            _compose_draft_main_quest(catalog, generation_config, clients, diagnostics),
            SelectionBudget(
                summary_segment_count=summary_settings.context_segment_count
            ),
        ),
        start=StartMainQuest(store, store, store),
    )


def _compose_draft_main_quest(
    catalog: PromptPackageCatalog,
    generation_config: GenerationConfigurationResolver,
    clients: _LlmClients,
    diagnostics: DiagnosticsLog,
) -> DraftMainQuest:
    """The one quest drafting of the game start and of a running game."""
    return DraftMainQuest(
        DeriveMainQuest(
            MainQuestPromptResolver(catalog),
            generation_config,
            _main_quest_derivation_port(clients),
            diagnostics,
        )
    )


def _main_quest_derivation_port(clients: _LlmClients) -> MainQuestDerivationPort:
    return RoutingMainQuestDerivationAdapter(
        adapters_by_provider(
            OpenAiCompatibleMainQuestDerivationAdapter,
            clients.providers,
            clients.router,
        )
    )


def _main_quest_check_port(clients: _LlmClients) -> MainQuestCheckPort:
    return RoutingMainQuestCheckAdapter(
        adapters_by_provider(
            OpenAiCompatibleMainQuestCheckAdapter, clients.providers, clients.router
        )
    )


def _world_tidy_port(clients: _LlmClients) -> WorldTidyPort:
    return RoutingWorldTidyAdapter(
        adapters_by_provider(
            OpenAiCompatibleWorldTidyAdapter, clients.providers, clients.router
        )
    )


def _compose_report_frontend_error(
    diagnostics: DiagnosticsLog,
) -> ReportFrontendError:
    return ReportFrontendError(diagnostics)


@dataclass(frozen=True, slots=True)
class _LlmClients:
    """Every provider, built once and reused across every task.

    Building all of them unconditionally — even when a fresh install only
    ever routes to one — keeps Composition Root simple and matches how
    ``RoutingXAdapter`` picks between pre-built adapters per call rather than
    constructing a client per request. Every provider uses the same
    ``OpenAiCompatibleClient``, differing only in which settings-resolver
    closure it was built with. No client resolves its settings (base_url,
    api_key) until a request actually goes out, so an unconfigured provider
    (e.g. no Groq key yet) does not prevent startup — see
    ``OpenAiCompatibleClient.complete``. ``providers`` is the one list every
    task's adapters are built from.
    """

    providers: tuple[ChatProvider, ...]
    transports: tuple[OpenAiCompatibleClient, ...]
    router: LogRouter


def _build_llm_clients(settings: ApiSettings, *, router: LogRouter) -> _LlmClients:
    def resolve_lmstudio_settings() -> OpenAiCompatibleSettings:
        # Reloaded on every call so that changes to configs/llm.toml (base_url,
        # timeout) take effect without restarting the server, matching the
        # per-call reload already used for task/model selection.
        runtime_configuration = TomlLlmConfigurationLoader().load(settings.llm_config_path)
        provider = runtime_configuration.provider("lmstudio")
        return lmstudio_settings(provider.base_url, timeout_seconds=provider.timeout_seconds)

    def resolve_groq_settings() -> OpenAiCompatibleSettings:
        runtime_configuration = TomlLlmConfigurationLoader().load(settings.llm_config_path)
        provider = runtime_configuration.provider("groq")
        return groq_settings(
            provider.base_url,
            api_token=provider.api_key,
            timeout_seconds=provider.timeout_seconds,
        )

    def resolve_gemini_settings() -> OpenAiCompatibleSettings:
        runtime_configuration = TomlLlmConfigurationLoader().load(settings.llm_config_path)
        provider = runtime_configuration.provider("gemini")
        return gemini_settings(
            provider.base_url,
            api_token=provider.api_key,
            timeout_seconds=provider.timeout_seconds,
        )

    lmstudio = OpenAiCompatibleClient(resolve_lmstudio_settings, router=router)
    groq = OpenAiCompatibleClient(resolve_groq_settings, router=router)
    gemini = OpenAiCompatibleClient(resolve_gemini_settings, router=router)
    return _LlmClients(
        providers=(
            ChatProvider("lmstudio", "LM Studio", lmstudio),
            ChatProvider("groq", "Groq", groq),
            ChatProvider("gemini", "Gemini", gemini),
        ),
        transports=(lmstudio, groq, gemini),
        router=router,
    )


def _compose_extract_story_turn_changes(
    settings: ApiSettings,
    catalog: PromptPackageCatalog,
    generation_config: GenerationConfigurationResolver,
    clients: _LlmClients,
    diagnostics: DiagnosticsLog,
) -> ExtractStoryTurnChanges:
    """The one extraction of the game start and of every turn."""
    return build_extract_story_turn_changes(
        ExtractionPromptSelectionResolver(catalog),
        generation_config,
        RoutingTurnExtractionAdapter(
            adapters_by_provider(
                OpenAiCompatibleTurnExtractionAdapter, clients.providers, clients.router
            )
        ),
        diagnostics,
        parts=TomlAppConfigurationLoader().load_extraction_parts(
            settings.config_path
        ),
    )


def _compose_propose_game_run(
    proposal_store: InMemoryProposalStore,
    settings: ApiSettings,
    catalog: PromptPackageCatalog,
    generation_config: GenerationConfigurationResolver,
    clients: _LlmClients,
    turn_schedule: TurnSchedulePolicy,
    diagnostics: DiagnosticsLog,
) -> ProposeGameRun:
    story_initializer = build_initialize_story(
        GenerateInitialStoryState(
            StoryInitializationPromptResolver(catalog),
            generation_config,
            RoutingStoryInitializationAdapter(
                adapters_by_provider(
                    OpenAiCompatibleStoryInitializationAdapter, clients.providers, clients.router
                )
            ),
            lambda: datetime.now(UTC),
            diagnostics,
        ),
        _compose_extract_story_turn_changes(
            settings, catalog, generation_config, clients, diagnostics
        ),
        _compose_draft_main_quest(catalog, generation_config, clients, diagnostics),
        diagnostics,
        turn_schedule=turn_schedule,
        approve_world=build_approve_initial_world(diagnostics=diagnostics),
    )
    return ProposeGameRun(story_initializer, proposal_store, diagnostics=diagnostics)


def _compose_confirm_game_run_proposal(
    store: PostgresGameStore,
    proposal_store: InMemoryProposalStore,
    catalog: PromptPackageCatalog,
    diagnostics: DiagnosticsLog,
) -> ConfirmGameRunProposal:
    validator = PromptProfileValidator(catalog)
    return ConfirmGameRunProposal(
        proposal_store,
        CreateGameRun(store, validator),
        DeriveFactVisibility(),
        diagnostics=diagnostics,
    )


def _compose_turn_operations(
    store: PostgresGameStore,
    inputs: PostgresPlayerInputStore,
    settings: ApiSettings,
    catalog: PromptPackageCatalog,
    generation_config: GenerationConfigurationResolver,
    clients: _LlmClients,
    world_tracking: WorldTrackingPolicy,
    summary_policy: SummaryPolicy,
    turn_schedule: TurnSchedulePolicy,
    diagnostics: DiagnosticsLog,
) -> TurnOperations:
    summary_settings = TomlAppConfigurationLoader().load_story_summary(
        settings.config_path
    )
    play = PlayStoryTurn(
        LoadGame(store, store),
        build_story_turn_context_selection(
            budget=SelectionBudget(
                summary_segment_count=summary_settings.context_segment_count
            ),
            diagnostics=diagnostics,
        ),
        GenerateStory(
            StoryPromptSelectionResolver(catalog),
            generation_config,
            RoutingStoryGenerationAdapter(
                adapters_by_provider(
                    OpenAiCompatibleStoryGenerationAdapter, clients.providers, clients.router
                )
            ),
            diagnostics,
        ),
        _compose_extract_story_turn_changes(
            settings, catalog, generation_config, clients, diagnostics
        ),
        build_approve_story_turn_changes(diagnostics=diagnostics),
        SummarizeStory(
            SummaryPromptSelectionResolver(catalog),
            generation_config,
            RoutingStorySummaryAdapter(
                adapters_by_provider(
                    OpenAiCompatibleStorySummaryAdapter, clients.providers, clients.router
                )
            ),
            diagnostics,
        ),
        CommitCompletedTurn(store, store, diagnostics),
        follow_main_quest=build_follow_main_quest(
            MainQuestPromptResolver(catalog),
            generation_config,
            _main_quest_check_port(clients),
            diagnostics,
        ),
        tidy_world=build_tidy_world(
            WorldTidyPromptResolver(catalog),
            generation_config,
            _world_tidy_port(clients),
            diagnostics,
        ),
        inputs=inputs,
        summary_policy=summary_policy,
        world_tracking=world_tracking,
        turn_schedule=turn_schedule,
        diagnostics=diagnostics,
    )
    return TurnOperations(
        submit=SubmitStoryTurn(store, inputs),
        replay=ReplayStoryInput(
            store, inputs, RewindStoryToInput(store, inputs, store)
        ),
        runner=BackgroundTurnRunner(ExecuteStoryTurn(play, inputs, diagnostics)),
        load_input=LoadPlayerInput(store, inputs),
        load_open_input=LoadOpenPlayerInput(store, inputs),
        load_continuation_options=LoadContinuationOptions(store, store),
        interrupt_pending=InterruptPendingTurns(inputs),
    )


def _modal_accounts_loader(
    scene_settings: SceneImageSettings, config_path: str, vault: ModalAccountVault
) -> Callable[[], tuple[ModalAccount, ...]]:
    """The file's and the entered accounts, each once; both are read per call."""
    modal = scene_settings.modal
    assert modal is not None  # the loader rejects an enabled feature without it
    return lambda: merge_accounts(
        load_modal_accounts(config_path, modal.url), vault.load_accounts()
    )


def _import_file_image_accounts(
    scene_settings: SceneImageSettings,
    config_path: str,
    vault: ModalAccountVault,
    diagnostics: DiagnosticsLog,
) -> None:
    """Once per start; a failure never stops the server."""
    modal = scene_settings.modal
    assert modal is not None
    importer = ModalFileAccountImport(
        lambda: load_modal_accounts(config_path, modal.url), vault
    )
    result = ImportFileImageAccounts(importer).apply(ImportFileImageAccountsRequest())
    if isinstance(result, Failure):
        diagnostics.record(ImageAccountImportFailed(result.error.kind.value))


def _build_modal_renderer(
    scene_settings: SceneImageSettings, load_accounts: Callable[[], tuple[ModalAccount, ...]]
) -> ModalSceneImageRenderer:
    modal = scene_settings.modal
    assert modal is not None
    return ModalSceneImageRenderer(lambda: modal, load_accounts, httpx.Client())


def _compose_scene_images(
    game_store: PostgresGameStore,
    image_store: PostgresSceneImageStore,
    setting_store: PostgresImageGenerationSettingStore,
    catalog_store: PostgresImageCatalogStore,
    account_directory: ModalImageAccountDirectory,
    account_store: PostgresImageAccountSelectionStore,
    renderer: ModalSceneImageRenderer,
    scene_settings: SceneImageSettings,
    settings: ApiSettings,
    catalog: PromptPackageCatalog,
    generation_config: GenerationConfigurationResolver,
    clients: _LlmClients,
    diagnostics: DiagnosticsLog,
) -> SceneImageOperations:
    modal = scene_settings.modal
    assert modal is not None
    defaults = SceneImageDefaults(
        turn_window=scene_settings.turn_window,
        width=scene_settings.width,
        height=scene_settings.height,
        model=modal.model,
        refine=scene_settings.refine,
        refine_model=scene_settings.refine_model,
        refine_strength=scene_settings.refine_strength,
        compact_prompt_max_words=scene_settings.compact_prompt_max_words,
        negative_prompt=modal.negative_prompt,
        refine_negative_prompt=modal.refine_negative_prompt,
    )
    prompt_writer = RoutingSceneImagePromptAdapter(
        adapters_by_provider(
            OpenAiCompatibleSceneImagePromptAdapter, clients.providers, clients.router
        )
    )
    compactor = RoutingCompactImagePromptAdapter(
        adapters_by_provider(
            OpenAiCompatibleCompactImagePromptAdapter, clients.providers, clients.router
        )
    )
    # A pending image older than the longest possible generation
    # (prompt calls plus two Modal stages) is treated as abandoned,
    # e.g. after a server restart, so it cannot block its turn forever.
    active_window = timedelta(seconds=2 * modal.timeout_seconds + 120)
    return SceneImageOperations(
        request=build_request_scene_image(
            LoadGame(game_store, game_store),
            image_store,
            ResolveImageGenerationPlan(
                setting_store, catalog_store, defaults, account_directory, account_store
            ),
            defaults,
            new_id=lambda: StableId(uuid4()),
            now=lambda: datetime.now(UTC),
            active_window=active_window,
            diagnostics=diagnostics,
        ),
        generate=GenerateSceneImage(
            ComposeImagePrompt(
                SceneImagePromptResolver(catalog),
                CompactImagePromptResolver(catalog),
                SceneImageGenreStyleResolver(catalog),
                generation_config,
                WriteDetailedImagePrompt(prompt_writer, diagnostics),
                CompactImagePrompt(compactor, scene_settings.compact_prompt_max_words),
                scene_settings.compact_prompt_max_words,
            ),
            RenderImage(renderer, diagnostics),
            image_store,
            now=lambda: datetime.now(UTC),
            diagnostics=diagnostics,
        ),
        list=ListSceneImages(game_store, image_store),
        load=LoadSceneImage(game_store, image_store),
        content=LoadSceneImageContent(game_store, image_store),
        capabilities=ReadSceneImageCapabilities(defaults),
        archive=ArchiveSceneImage(
            game_store,
            image_store,
            image_store,
            now=lambda: datetime.now(UTC),
            active_window=active_window,
        ),
    )


def _compose_start_playthrough(
    store: PostgresGameStore,
    catalog: PromptPackageCatalog,
    diagnostics: DiagnosticsLog,
) -> StartPlaythrough:
    validator = PromptProfileValidator(catalog)
    return StartPlaythrough(
        LoadGame(store, store),
        CreateGameRun(store, validator),
        store,
        diagnostics=diagnostics,
    )


app = create_app()
