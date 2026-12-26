"""PostgreSQL adapter for stored player inputs."""

from __future__ import annotations

from typing import Any

import psycopg
from psycopg.errors import ForeignKeyViolation, UniqueViolation

from story_game.application.player_input import (
    NewPlayerInput,
    PlayerInput,
    PlayerInputFailure,
    PlayerInputStatus,
)
from story_game.domain import DomainError, StableId
from story_game.infrastructure.persistence.errors import (
    PersistenceConflictError,
    PersistenceConsistencyError,
    PersistenceError,
    PersistenceNotFoundError,
)

from .connection import PostgresConnectionFactory


class PostgresPlayerInputStore:
    """Implement ``PlayerInputStore``; ``done`` is set only by ``commit_turn``."""

    def __init__(self, connections: PostgresConnectionFactory) -> None:
        self._connections = connections

    def create_pending(self, new_input: NewPlayerInput) -> PlayerInput:
        try:
            with self._connections.connect() as connection:
                with connection.transaction():
                    row = connection.execute(
                        """
                        INSERT INTO player_inputs (
                            input_id, run_id, issuer, subject, text, status
                        ) VALUES (%s, %s, %s, %s, %s, 'pending')
                        RETURNING *
                        """,
                        (
                            new_input.input_id.value,
                            new_input.run_id.value,
                            new_input.issuer,
                            new_input.subject,
                            new_input.text,
                        ),
                    ).fetchone()
            assert row is not None  # INSERT ... RETURNING
            return _to_input(row)
        except UniqueViolation as error:
            raise PersistenceConflictError(
                "Der GameRun hat bereits eine laufende Eingabe oder die Eingabe "
                f"existiert bereits: {new_input.input_id}"
            ) from error
        except ForeignKeyViolation as error:
            raise PersistenceNotFoundError(
                f"Der GameRun existiert nicht: {new_input.run_id}"
            ) from error
        except DomainError as error:
            raise PersistenceConsistencyError(
                "Die gespeicherte Eingabe ist ungültig"
            ) from error
        except psycopg.Error as error:
            raise PersistenceError(
                f"Die Eingabe konnte nicht gespeichert werden: {new_input.run_id}"
            ) from error

    def mark_failed(
        self, run_id: StableId, input_id: StableId, failure: PlayerInputFailure
    ) -> PlayerInput:
        try:
            with self._connections.connect() as connection:
                with connection.transaction():
                    row = connection.execute(
                        """
                        UPDATE player_inputs
                        SET status = 'failed', error_kind = %s, error_message = %s,
                            timeout_seconds = %s, updated_at = CURRENT_TIMESTAMP
                        WHERE run_id = %s AND input_id = %s AND status = 'pending'
                        RETURNING *
                        """,
                        (
                            failure.kind,
                            failure.message,
                            failure.timeout_seconds,
                            run_id.value,
                            input_id.value,
                        ),
                    ).fetchone()
                    if row is None:
                        self._require_exists(connection, run_id, input_id)
                        raise PersistenceConflictError(
                            f"Die Eingabe läuft nicht mehr: {input_id}"
                        )
            return _to_input(row)
        except (PersistenceConflictError, PersistenceNotFoundError):
            raise
        except psycopg.Error as error:
            raise PersistenceError(
                f"Die Eingabe konnte nicht aktualisiert werden: {input_id}"
            ) from error

    def get(self, run_id: StableId, input_id: StableId) -> PlayerInput:
        try:
            with self._connections.connect() as connection:
                row = connection.execute(
                    "SELECT * FROM player_inputs WHERE run_id = %s AND input_id = %s",
                    (run_id.value, input_id.value),
                ).fetchone()
            if row is None:
                raise PersistenceNotFoundError(
                    f"Die Eingabe existiert nicht: {input_id}"
                )
            return _to_input(row)
        except PersistenceNotFoundError:
            raise
        except DomainError as error:
            raise PersistenceConsistencyError(
                f"Die gespeicherte Eingabe ist ungültig: {input_id}"
            ) from error
        except psycopg.Error as error:
            raise PersistenceError(
                f"Die Eingabe konnte nicht geladen werden: {input_id}"
            ) from error

    def open_input(self, run_id: StableId) -> PlayerInput | None:
        try:
            with self._connections.connect() as connection:
                row = connection.execute(
                    """
                    SELECT * FROM player_inputs
                    WHERE run_id = %s AND status IN ('pending', 'failed')
                    ORDER BY created_at DESC, input_id
                    LIMIT 1
                    """,
                    (run_id.value,),
                ).fetchone()
            return None if row is None else _to_input(row)
        except DomainError as error:
            raise PersistenceConsistencyError(
                f"Die gespeicherte Eingabe ist ungültig: {run_id}"
            ) from error
        except psycopg.Error as error:
            raise PersistenceError(
                f"Die offene Eingabe konnte nicht geladen werden: {run_id}"
            ) from error

    def archive_failed(self, run_id: StableId) -> int:
        try:
            with self._connections.connect() as connection:
                with connection.transaction():
                    cursor = connection.execute(
                        """
                        UPDATE player_inputs
                        SET status = 'archived', error_kind = NULL,
                            error_message = NULL, timeout_seconds = NULL,
                            archived_at = CURRENT_TIMESTAMP,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE run_id = %s AND status = 'failed'
                        """,
                        (run_id.value,),
                    )
                    return cursor.rowcount
        except psycopg.Error as error:
            raise PersistenceError(
                f"Die fehlgeschlagene Eingabe konnte nicht archiviert werden: {run_id}"
            ) from error

    def reopen_failed(self, run_id: StableId, input_id: StableId) -> PlayerInput:
        try:
            with self._connections.connect() as connection:
                with connection.transaction():
                    row = connection.execute(
                        """
                        UPDATE player_inputs
                        SET status = 'pending', error_kind = NULL, error_message = NULL,
                            timeout_seconds = NULL, updated_at = CURRENT_TIMESTAMP
                        WHERE run_id = %s AND input_id = %s AND status = 'failed'
                        RETURNING *
                        """,
                        (run_id.value, input_id.value),
                    ).fetchone()
                    if row is None:
                        self._require_exists(connection, run_id, input_id)
                        raise PersistenceConflictError(
                            f"Die Eingabe ist nicht fehlgeschlagen: {input_id}"
                        )
            return _to_input(row)
        except (PersistenceConflictError, PersistenceNotFoundError):
            raise
        except UniqueViolation as error:
            raise PersistenceConflictError(
                f"Der GameRun hat bereits eine laufende Eingabe: {run_id}"
            ) from error
        except psycopg.Error as error:
            raise PersistenceError(
                f"Die Eingabe konnte nicht wieder geöffnet werden: {input_id}"
            ) from error

    def replace_failed(
        self, run_id: StableId, input_id: StableId, new_input: NewPlayerInput
    ) -> PlayerInput:
        try:
            with self._connections.connect() as connection:
                with connection.transaction():
                    archived = connection.execute(
                        """
                        UPDATE player_inputs
                        SET status = 'archived', error_kind = NULL, error_message = NULL,
                            timeout_seconds = NULL, archived_at = CURRENT_TIMESTAMP,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE run_id = %s AND input_id = %s AND status = 'failed'
                        """,
                        (run_id.value, input_id.value),
                    )
                    if archived.rowcount != 1:
                        self._require_exists(connection, run_id, input_id)
                        raise PersistenceConflictError(
                            f"Die Eingabe ist nicht fehlgeschlagen: {input_id}"
                        )
                    row = connection.execute(
                        """
                        INSERT INTO player_inputs (
                            input_id, run_id, issuer, subject, text, status
                        ) VALUES (%s, %s, %s, %s, %s, 'pending')
                        RETURNING *
                        """,
                        (
                            new_input.input_id.value,
                            run_id.value,
                            new_input.issuer,
                            new_input.subject,
                            new_input.text,
                        ),
                    ).fetchone()
            assert row is not None  # INSERT ... RETURNING
            return _to_input(row)
        except (PersistenceConflictError, PersistenceNotFoundError):
            raise
        except UniqueViolation as error:
            raise PersistenceConflictError(
                "Die Eingabe existiert bereits oder der GameRun hat eine laufende "
                f"Eingabe: {new_input.input_id}"
            ) from error
        except psycopg.Error as error:
            raise PersistenceError(
                f"Die Eingabe konnte nicht ersetzt werden: {input_id}"
            ) from error

    def fail_all_pending(self, failure: PlayerInputFailure) -> int:
        try:
            with self._connections.connect() as connection:
                with connection.transaction():
                    cursor = connection.execute(
                        """
                        UPDATE player_inputs
                        SET status = 'failed', error_kind = %s, error_message = %s,
                            timeout_seconds = %s, updated_at = CURRENT_TIMESTAMP
                        WHERE status = 'pending'
                        """,
                        (failure.kind, failure.message, failure.timeout_seconds),
                    )
                    return cursor.rowcount
        except psycopg.Error as error:
            raise PersistenceError(
                "Die laufenden Eingaben konnten nicht abgebrochen werden"
            ) from error

    @staticmethod
    def _require_exists(
        connection: psycopg.Connection[Any], run_id: StableId, input_id: StableId
    ) -> None:
        found = connection.execute(
            "SELECT 1 FROM player_inputs WHERE run_id = %s AND input_id = %s",
            (run_id.value, input_id.value),
        ).fetchone()
        if found is None:
            raise PersistenceNotFoundError(f"Die Eingabe existiert nicht: {input_id}")


def _to_input(row: dict[str, Any]) -> PlayerInput:
    failure = (
        None
        if row["error_kind"] is None
        else PlayerInputFailure(
            str(row["error_kind"]),
            str(row["error_message"]),
            None if row["timeout_seconds"] is None else float(row["timeout_seconds"]),
        )
    )
    return PlayerInput(
        input_id=StableId(row["input_id"]),
        run_id=StableId(row["run_id"]),
        issuer=str(row["issuer"]),
        subject=str(row["subject"]),
        text=None if row["text"] is None else str(row["text"]),
        status=PlayerInputStatus(str(row["status"])),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        failure=failure,
        turn_id=None if row["turn_id"] is None else StableId(row["turn_id"]),
        archived_at=row["archived_at"],
    )
