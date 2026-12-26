"""Persist one state-only configuration revision."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.ports import (
    ConfigurationRevisionWriter,
    GameRunReader,
    GameStateStoreError,
)
from story_game.application.run_initiator import RunInitiator
from story_game.domain import DomainError, GameConfiguration, GameState, StableId, StateRevision

from .error_mapping import map_game_state_error
from .errors import GameStateOperationError
from .membership import load_member_run
from .prompt_profile_validation import PromptProfileValidator
from story_game.application.game_models import ConfigurationPersistenceRequest


@dataclass(frozen=True, slots=True)
class UpdateGameConfigurationRequest:
    run_id: StableId
    initiator: RunInitiator
    base_revision: StateRevision
    configuration: GameConfiguration


class UpdateGameConfiguration:
    def __init__(
        self,
        run_reader: GameRunReader,
        writer: ConfigurationRevisionWriter,
        validator: PromptProfileValidator,
    ) -> None:
        self.run_reader = run_reader
        self.writer = writer
        self.validator = validator

    def apply(
        self, request: UpdateGameConfigurationRequest
    ) -> OperationResult[GameState, GameStateOperationError]:
        # Before the validation: a non-member learns nothing about the request.
        member = load_member_run(
            self.run_reader,
            request.run_id,
            request.initiator.issuer,
            request.initiator.subject,
        )
        if isinstance(member, Failure):
            return member
        validation_error = self.validator.validate(request.configuration)
        if validation_error is not None:
            return Failure(validation_error)
        persistence_request = ConfigurationPersistenceRequest(
            request.run_id, request.base_revision, request.configuration
        )
        try:
            state = self.writer.update_configuration(persistence_request)
        except (GameStateStoreError, DomainError) as error:
            return Failure(map_game_state_error(error))
        return Success(state)
