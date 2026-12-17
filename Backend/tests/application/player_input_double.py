"""In-memory ``PlayerInputStore`` for tests of operations that store inputs."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

from story_game.application.player_input import (
    NewPlayerInput,
    PlayerInput,
    PlayerInputFailure,
    PlayerInputStatus,
)
from story_game.application.ports import GameStateConflictError, GameStateNotFoundError


class InMemoryPlayerInputStore:
    def __init__(self) -> None:
        self.inputs: dict[object, PlayerInput] = {}

    def create_pending(self, new_input: NewPlayerInput) -> PlayerInput:
        if new_input.input_id in self.inputs or any(
            item.run_id == new_input.run_id and item.status is PlayerInputStatus.PENDING
            for item in self.inputs.values()
        ):
            raise GameStateConflictError("Eingabe läuft bereits")
        now = datetime.now(UTC)
        created = PlayerInput(
            new_input.input_id,
            new_input.run_id,
            new_input.issuer,
            new_input.subject,
            new_input.text,
            PlayerInputStatus.PENDING,
            now,
            now,
        )
        self.inputs[new_input.input_id] = created
        return created

    def mark_failed(self, run_id, input_id, failure: PlayerInputFailure) -> PlayerInput:
        current = self.get(run_id, input_id)
        if current.status is not PlayerInputStatus.PENDING:
            raise GameStateConflictError("Eingabe läuft nicht mehr")
        failed = replace(
            current,
            status=PlayerInputStatus.FAILED,
            failure=failure,
            updated_at=datetime.now(UTC),
        )
        self.inputs[input_id] = failed
        return failed

    def get(self, run_id, input_id) -> PlayerInput:
        found = self.inputs.get(input_id)
        if found is None or found.run_id != run_id:
            raise GameStateNotFoundError("Eingabe existiert nicht")
        return found

    def open_input(self, run_id) -> PlayerInput | None:
        open_ones = [
            item
            for item in self.inputs.values()
            if item.run_id == run_id
            and item.status in (PlayerInputStatus.PENDING, PlayerInputStatus.FAILED)
        ]
        return max(open_ones, key=lambda item: item.created_at, default=None)

    def archive_failed(self, run_id) -> int:
        failed = [
            item
            for item in self.inputs.values()
            if item.run_id == run_id and item.status is PlayerInputStatus.FAILED
        ]
        for item in failed:
            self.inputs[item.input_id] = replace(
                item,
                status=PlayerInputStatus.ARCHIVED,
                failure=None,
                archived_at=datetime.now(UTC),
                updated_at=datetime.now(UTC),
            )
        return len(failed)

    def reopen_failed(self, run_id, input_id) -> PlayerInput:
        current = self.get(run_id, input_id)
        if current.status is not PlayerInputStatus.FAILED or self._has_pending(run_id):
            raise GameStateConflictError("Eingabe nicht wieder zu öffnen")
        reopened = replace(
            current,
            status=PlayerInputStatus.PENDING,
            failure=None,
            updated_at=datetime.now(UTC),
        )
        self.inputs[input_id] = reopened
        return reopened

    def replace_failed(self, run_id, input_id, new_input: NewPlayerInput) -> PlayerInput:
        current = self.get(run_id, input_id)
        if (
            current.status is not PlayerInputStatus.FAILED
            or new_input.input_id in self.inputs
            or self._has_pending(run_id)
        ):
            raise GameStateConflictError("Eingabe nicht zu ersetzen")
        self.inputs[input_id] = replace(
            current,
            status=PlayerInputStatus.ARCHIVED,
            failure=None,
            archived_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        return self.create_pending(new_input)

    def _has_pending(self, run_id) -> bool:
        return any(
            item.run_id == run_id and item.status is PlayerInputStatus.PENDING
            for item in self.inputs.values()
        )

    def fail_all_pending(self, failure: PlayerInputFailure) -> int:
        pending = [
            item for item in self.inputs.values() if item.status is PlayerInputStatus.PENDING
        ]
        for item in pending:
            self.mark_failed(item.run_id, item.input_id, failure)
        return len(pending)

    def complete(self, request) -> None:
        """What a committing store does in the same transaction as the turn."""
        current = self.get(request.run_id, request.input_id)
        if current.status is not PlayerInputStatus.PENDING:
            raise GameStateConflictError("Eingabe läuft nicht")
        self.inputs[request.input_id] = replace(
            current,
            status=PlayerInputStatus.DONE,
            turn_id=request.turn.id,
            updated_at=datetime.now(UTC),
        )
