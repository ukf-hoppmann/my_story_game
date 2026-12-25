"""Composable operations for persisted game runs and state revisions."""

from .commit_completed_turn import CommitCompletedTurn, CommitCompletedTurnRequest
from .create_game_run import CreateGameRun, CreateGameRunRequest
from .edit_character import EditRunCharacter, EditRunCharacterRequest
from .errors import (
    GameStateOperationError,
    InvalidPromptPackageReference,
    InvalidPromptSelection,
    PromptPackageConfigurationInvalid,
    RunAccessDenied,
    RunConflict,
    RunNotFound,
    RunTurnInProgress,
    StateRejected,
    StateStoreUnavailable,
    StoredStateInvalid,
)
from .list_playable_runs import ListPlayableRuns, ListPlayableRunsRequest
from .load_game import LoadGame, LoadGameRequest
from story_game.application.game_models import (
    CompletedTurnPersistenceRequest,
    ConfigurationPersistenceRequest,
    LoadedGame,
    RunSummary,
)
from .operations import GameStateOperations
from .update_configuration import (
    UpdateGameConfiguration,
    UpdateGameConfigurationRequest,
)
from .prompt_profile_validation import PromptProfileValidator

__all__ = [
    "CommitCompletedTurn",
    "CommitCompletedTurnRequest",
    "CompletedTurnPersistenceRequest",
    "ConfigurationPersistenceRequest",
    "CreateGameRun",
    "CreateGameRunRequest",
    "EditRunCharacter",
    "EditRunCharacterRequest",
    "GameStateOperationError",
    "GameStateOperations",
    "LoadGame",
    "LoadGameRequest",
    "LoadedGame",
    "InvalidPromptPackageReference",
    "InvalidPromptSelection",
    "ListPlayableRuns",
    "ListPlayableRunsRequest",
    "PromptPackageConfigurationInvalid",
    "PromptProfileValidator",
    "RunAccessDenied",
    "RunConflict",
    "RunNotFound",
    "RunSummary",
    "RunTurnInProgress",
    "StateRejected",
    "StateStoreUnavailable",
    "StoredStateInvalid",
    "UpdateGameConfiguration",
    "UpdateGameConfigurationRequest",
]
