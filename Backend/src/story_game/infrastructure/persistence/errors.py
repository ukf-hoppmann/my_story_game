"""Compatibility names for application-owned persistence port failures."""

from story_game.application.ports import (
    GameStateConflictError,
    GameStateConsistencyError,
    GameStateNotFoundError,
    GameStateStoreError,
    GameStateTurnInProgressError,
)


PersistenceError = GameStateStoreError
PersistenceNotFoundError = GameStateNotFoundError
PersistenceConflictError = GameStateConflictError
PersistenceConsistencyError = GameStateConsistencyError
PersistenceTurnInProgressError = GameStateTurnInProgressError

__all__ = [
    "PersistenceConflictError",
    "PersistenceConsistencyError",
    "PersistenceError",
    "PersistenceNotFoundError",
    "PersistenceTurnInProgressError",
]
