"""Transactional PostgreSQL adapter for game runs and state revisions."""

from __future__ import annotations

import json
from typing import Any

import psycopg
from psycopg.errors import UniqueViolation

from story_game.application.game_models import (
    CompletedTurnPersistenceRequest,
    ConfigurationPersistenceRequest,
    RewindPersistenceRequest,
    StateChangePersistenceRequest,
    RunSummary,
)
from story_game.domain import (
    DomainError,
    GameRole,
    GameRun,
    GameRunMember,
    GameRunStatus,
    GameState,
    StableId,
    StateRevision,
)
from story_game.infrastructure.persistence.errors import (
    PersistenceConflictError,
    PersistenceConsistencyError,
    PersistenceError,
    PersistenceNotFoundError,
    PersistenceTurnInProgressError,
)

from .connection import PostgresConnectionFactory
from .snapshot_reader import PostgresSnapshotReader
from .snapshot_writer import PostgresSnapshotWriter
from .story_writer import StorySnapshotWriter


class PostgresGameStore:
    """Implement narrow application ports with one atomic transaction per write."""

    def __init__(self, connections: PostgresConnectionFactory) -> None:
        self.connections = connections
        self.snapshot_reader = PostgresSnapshotReader()
        self.snapshot_writer = PostgresSnapshotWriter()
        self.story_writer = StorySnapshotWriter()

    def create(
        self,
        run: GameRun,
        state: GameState,
        continuation_options: tuple[str, ...] = (),
    ) -> None:
        try:
            with self.connections.connect() as connection:
                with connection.transaction():
                    connection.execute(
                        """
                        INSERT INTO game_runs (
                            run_id, name, status, current_revision,
                            created_at, updated_at
                        ) VALUES (%s, %s, %s, %s, %s, %s)
                        """,
                        (
                            run.id.value,
                            run.name,
                            run.status.value,
                            run.current_revision.value,
                            run.created_at,
                            run.updated_at,
                        ),
                    )
                    if continuation_options:
                        # No set keeps the column default, so a database that
                        # is not yet at migration 016 (older-schema tests) still accepts a run.
                        self._set_continuation_options(
                            connection, run.id, continuation_options
                        )
                    for member in run.members:
                        connection.execute(
                            """
                            INSERT INTO game_run_members (
                                run_id, issuer, subject, game_role
                            ) VALUES (%s, %s, %s, %s)
                            """,
                            (
                                run.id.value,
                                member.issuer,
                                member.subject,
                                member.game_role.value,
                            ),
                        )
                        for position, entity_id in enumerate(
                            member.controlled_entity_ids
                        ):
                            connection.execute(
                                """
                                INSERT INTO game_run_member_controlled_entities (
                                    run_id, issuer, subject, position, entity_id
                                ) VALUES (%s, %s, %s, %s, %s)
                                """,
                                (
                                    run.id.value,
                                    member.issuer,
                                    member.subject,
                                    position,
                                    entity_id.value,
                                ),
                            )
                    self._insert_revision(
                        connection, run.id, StateRevision(1), previous=None
                    )
                    self.snapshot_writer.write(connection, state)
        except UniqueViolation as error:
            raise PersistenceConflictError(
                f"Der GameRun existiert bereits oder enthält doppelte Daten: {run.id}"
            ) from error
        except psycopg.Error as error:
            raise PersistenceError(
                f"Der GameRun konnte nicht gespeichert werden: {run.id}"
            ) from error

    def load_run(self, run_id: StableId) -> GameRun:
        try:
            with self.connections.connect() as connection:
                row = connection.execute(
                    "SELECT * FROM game_runs WHERE run_id = %s", (run_id.value,)
                ).fetchone()
                if row is None:
                    raise PersistenceNotFoundError(
                        f"Der GameRun existiert nicht: {run_id}"
                    )
                member_rows = connection.execute(
                    """
                    SELECT * FROM game_run_members
                    WHERE run_id = %s
                    ORDER BY issuer, subject
                    """,
                    (run_id.value,),
                ).fetchall()
                controlled_rows = connection.execute(
                    """
                    SELECT issuer, subject, entity_id
                    FROM game_run_member_controlled_entities
                    WHERE run_id = %s
                    ORDER BY issuer, subject, position
                    """,
                    (run_id.value,),
                ).fetchall()
                controlled_by_member: dict[tuple[str, str], list[StableId]] = {}
                for controlled in controlled_rows:
                    key = (str(controlled["issuer"]), str(controlled["subject"]))
                    controlled_by_member.setdefault(key, []).append(
                        StableId(controlled["entity_id"])
                    )
                return GameRun(
                    id=run_id,
                    name=str(row["name"]),
                    status=GameRunStatus(str(row["status"])),
                    current_revision=StateRevision(int(row["current_revision"])),
                    members=tuple(
                        GameRunMember(
                            issuer=str(member["issuer"]),
                            subject=str(member["subject"]),
                            game_role=GameRole(str(member["game_role"])),
                            controlled_entity_ids=tuple(
                                controlled_by_member.get(
                                    (str(member["issuer"]), str(member["subject"])), ()
                                )
                            ),
                        )
                        for member in member_rows
                    ),
                    created_at=row["created_at"],
                    updated_at=row["updated_at"],
                )
        except PersistenceNotFoundError:
            raise
        except DomainError as error:
            raise PersistenceConsistencyError(
                f"Der gespeicherte GameRun ist ungültig: {run_id}"
            ) from error
        except psycopg.Error as error:
            raise PersistenceError(
                f"Der GameRun konnte nicht geladen werden: {run_id}"
            ) from error

    def load_continuation_options(self, run_id: StableId) -> tuple[str, ...]:
        try:
            with self.connections.connect() as connection:
                row = connection.execute(
                    "SELECT continuation_options FROM game_runs WHERE run_id = %s",
                    (run_id.value,),
                ).fetchone()
        except psycopg.Error as error:
            raise PersistenceError(
                f"Die Fortsetzungsvorschläge konnten nicht gelesen werden: {run_id}"
            ) from error
        if row is None:
            raise PersistenceNotFoundError(f"Der GameRun existiert nicht: {run_id}")
        return tuple(str(option) for option in row["continuation_options"])

    def load_state(
        self,
        run_id: StableId,
        *,
        revision: StateRevision | None = None,
    ) -> GameState:
        try:
            with self.connections.connect() as connection:
                selected_revision = revision or self._current_revision(
                    connection, run_id
                )
                return self.snapshot_reader.read(
                    connection, run_id, selected_revision
                )
        except PersistenceNotFoundError:
            raise
        except (DomainError, KeyError, ValueError, TypeError) as error:
            raise PersistenceConsistencyError(
                f"Der gespeicherte GameState ist ungültig: {run_id}"
            ) from error
        except psycopg.Error as error:
            raise PersistenceError(
                f"Der GameState konnte nicht geladen werden: {run_id}"
            ) from error

    def update_configuration(
        self, request: ConfigurationPersistenceRequest
    ) -> GameState:
        try:
            with self.connections.connect() as connection:
                with connection.transaction():
                    current_revision = self._locked_revision(
                        connection, request.run_id
                    )
                    self._require_current(current_revision, request.base_revision)
                    current = self.snapshot_reader.read(
                        connection, request.run_id, current_revision
                    )
                    updated = current.reconfigure(
                        request.configuration, base_revision=request.base_revision
                    )
                    self._persist_advanced_state(connection, current, updated)
                    return updated
        except (PersistenceConflictError, PersistenceNotFoundError):
            raise
        except psycopg.Error as error:
            raise PersistenceError(
                f"Die Konfiguration konnte nicht gespeichert werden: {request.run_id}"
            ) from error

    def commit_changes(self, request: StateChangePersistenceRequest) -> GameState:
        try:
            with self.connections.connect() as connection:
                with connection.transaction():
                    current_revision = self._locked_revision(
                        connection, request.run_id
                    )
                    self._require_current(
                        current_revision, request.changes.base_revision
                    )
                    self._require_no_pending_input(connection, request.run_id)
                    current = self._read_stored_state(
                        connection, request.run_id, current_revision
                    )
                    updated = current.apply(request.changes)
                    self._persist_advanced_state(connection, current, updated)
                    return updated
        except (PersistenceConflictError, PersistenceNotFoundError):
            raise
        except psycopg.Error as error:
            raise PersistenceError(
                f"Die Änderung konnte nicht gespeichert werden: {request.run_id}"
            ) from error

    def _read_stored_state(
        self,
        connection: psycopg.Connection[Any],
        run_id: StableId,
        revision: StateRevision,
    ) -> GameState:
        """Read a state to change it; a broken stored state is not a rejection
        of the change."""
        try:
            return self.snapshot_reader.read(connection, run_id, revision)
        except (DomainError, KeyError, ValueError, TypeError) as error:
            raise PersistenceConsistencyError(
                f"Der gespeicherte GameState ist ungültig: {run_id}"
            ) from error

    def commit_turn(self, request: CompletedTurnPersistenceRequest) -> GameState:
        try:
            with self.connections.connect() as connection:
                with connection.transaction():
                    current_revision = self._locked_revision(
                        connection, request.run_id
                    )
                    self._require_current(
                        current_revision, request.changes.base_revision
                    )
                    current = self.snapshot_reader.read(
                        connection, request.run_id, current_revision
                    )
                    updated = current.complete_turn(
                        request.changes, request.turn, request.new_summary_segment
                    )
                    self._insert_revision(
                        connection,
                        request.run_id,
                        updated.revision,
                        previous=current_revision,
                    )
                    self.snapshot_writer.write(connection, updated)
                    self.story_writer.append_turn(
                        connection, request.run_id, request.turn
                    )
                    if request.new_summary_segment is not None:
                        self.story_writer.append_summary_segment(
                            connection, request.run_id, request.new_summary_segment
                        )
                    self._complete_input(connection, request)
                    self._update_head(connection, request.run_id, updated.revision)
                    self._set_continuation_options(
                        connection, request.run_id, request.continuation_options
                    )
                    return updated
        except (PersistenceConflictError, PersistenceNotFoundError):
            raise
        except UniqueViolation as error:
            raise PersistenceConflictError(
                f"Der StoryTurn wurde bereits gespeichert: {request.turn.id}"
            ) from error
        except psycopg.Error as error:
            raise PersistenceError(
                f"Der StoryTurn konnte nicht gespeichert werden: {request.run_id}"
            ) from error

    def rewind(self, request: RewindPersistenceRequest) -> GameState:
        """Copy the state before the input's turn into a new revision and
        archive that turn and everything after it, in one transaction."""
        try:
            with self.connections.connect() as connection:
                with connection.transaction():
                    current_revision = self._locked_revision(
                        connection, request.run_id
                    )
                    self._require_current(current_revision, request.base_revision)
                    self._require_no_pending_input(connection, request.run_id)
                    sequence, target_revision = self._answered_turn(
                        connection, request
                    )
                    current = self.snapshot_reader.read(
                        connection, request.run_id, current_revision
                    )
                    target = self.snapshot_reader.read(
                        connection, request.run_id, target_revision
                    )
                    rewound = current.rewound_to(target)
                    self._persist_advanced_state(connection, current, rewound)
                    self._archive_from(connection, request.run_id, sequence)
                    self._set_input_after_rewind(connection, request)
                    self._set_continuation_options(connection, request.run_id, ())
                    return rewound
        except (
            PersistenceConflictError,
            PersistenceNotFoundError,
        ):
            raise
        except psycopg.errors.UniqueViolation as error:
            raise PersistenceConflictError(
                "Die Eingabe nach dem Zurückspulen existiert bereits oder der GameRun "
                f"hat eine laufende Eingabe: {request.run_id}"
            ) from error
        except (DomainError, KeyError, ValueError, TypeError) as error:
            raise PersistenceConsistencyError(
                f"Der GameRun kann nicht zurückgespult werden: {request.run_id}"
            ) from error
        except psycopg.Error as error:
            raise PersistenceError(
                f"Der GameRun konnte nicht zurückgespult werden: {request.run_id}"
            ) from error

    def list_for_member(self, issuer: str, subject: str) -> tuple[RunSummary, ...]:
        try:
            with self.connections.connect() as connection:
                rows = connection.execute(
                    """
                    SELECT r.run_id, r.name, r.status, r.current_revision,
                           r.updated_at, m.game_role
                    FROM game_run_members m
                    JOIN game_runs r ON r.run_id = m.run_id
                    WHERE m.issuer = %s AND m.subject = %s
                    ORDER BY r.updated_at DESC
                    """,
                    (issuer, subject),
                ).fetchall()
                return tuple(
                    RunSummary(
                        run_id=StableId(row["run_id"]),
                        name=str(row["name"]),
                        status=GameRunStatus(str(row["status"])),
                        current_revision=StateRevision(int(row["current_revision"])),
                        game_role=GameRole(str(row["game_role"])),
                        updated_at=row["updated_at"],
                    )
                    for row in rows
                )
        except DomainError as error:
            raise PersistenceConsistencyError(
                "Die gespeicherte Laufliste ist ungültig"
            ) from error
        except psycopg.Error as error:
            raise PersistenceError(
                "Die Läufe konnten nicht geladen werden"
            ) from error

    @staticmethod
    def _require_no_pending_input(
        connection: psycopg.Connection[Any], run_id: StableId
    ) -> None:
        pending = connection.execute(
            "SELECT 1 FROM player_inputs WHERE run_id = %s AND status = 'pending'",
            (run_id.value,),
        ).fetchone()
        if pending is not None:
            raise PersistenceTurnInProgressError("Im GameRun läuft bereits ein Zug")

    @staticmethod
    def _answered_turn(
        connection: psycopg.Connection[Any], request: RewindPersistenceRequest
    ) -> tuple[int, StateRevision]:
        """Sequence and base revision of the active turn a ``done`` input answered."""
        row = connection.execute(
            """
            SELECT t.sequence, t.based_on_revision
            FROM player_inputs i
            JOIN story_turns t ON t.run_id = i.run_id AND t.turn_id = i.turn_id
            WHERE i.run_id = %s AND i.input_id = %s
              AND i.status = 'done' AND t.archived_at IS NULL
            """,
            (request.run_id.value, request.input_id.value),
        ).fetchone()
        if row is None:
            raise PersistenceNotFoundError(
                f"Die beantwortete Eingabe existiert nicht: {request.input_id}"
            )
        return int(row["sequence"]), StateRevision(int(row["based_on_revision"]))

    @staticmethod
    def _archive_from(
        connection: psycopg.Connection[Any], run_id: StableId, sequence: int
    ) -> None:
        """Mark the turn with ``sequence`` and everything after it as archived."""
        connection.execute(
            """
            UPDATE player_inputs
            SET status = 'archived', error_kind = NULL, error_message = NULL,
                timeout_seconds = NULL, archived_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE run_id = %(run)s AND (
                status = 'failed'
                OR (status = 'done' AND turn_id IN (
                    SELECT turn_id FROM story_turns
                    WHERE run_id = %(run)s AND sequence >= %(sequence)s
                      AND archived_at IS NULL))
            )
            """,
            {"run": run_id.value, "sequence": sequence},
        )
        connection.execute(
            """
            UPDATE story_turns SET archived_at = CURRENT_TIMESTAMP
            WHERE run_id = %s AND sequence >= %s AND archived_at IS NULL
            """,
            (run_id.value, sequence),
        )
        connection.execute(
            """
            UPDATE story_summary_segments SET archived_at = CURRENT_TIMESTAMP
            WHERE run_id = %s AND through_sequence >= %s AND archived_at IS NULL
            """,
            (run_id.value, sequence),
        )
        connection.execute(
            """
            UPDATE scene_images SET archived_at = CURRENT_TIMESTAMP
            WHERE run_id = %s AND turn_sequence >= %s AND archived_at IS NULL
            """,
            (run_id.value, sequence),
        )

    @staticmethod
    def _set_input_after_rewind(
        connection: psycopg.Connection[Any], request: RewindPersistenceRequest
    ) -> None:
        """Reopen the target input or store its replacement, as part of the rewind."""
        if request.reopen_input:
            reopened = connection.execute(
                """
                UPDATE player_inputs
                SET status = 'pending', turn_id = NULL, archived_at = NULL,
                    error_kind = NULL, error_message = NULL, timeout_seconds = NULL,
                    updated_at = CURRENT_TIMESTAMP
                WHERE run_id = %s AND input_id = %s AND status = 'archived'
                """,
                (request.run_id.value, request.input_id.value),
            )
            if reopened.rowcount != 1:
                raise PersistenceNotFoundError(
                    f"Die Eingabe kann nicht wieder geöffnet werden: {request.input_id}"
                )
        elif request.replacement is not None:
            new_input = request.replacement
            connection.execute(
                """
                INSERT INTO player_inputs (input_id, run_id, issuer, subject, text, status)
                VALUES (%s, %s, %s, %s, %s, 'pending')
                """,
                (
                    new_input.input_id.value,
                    new_input.run_id.value,
                    new_input.issuer,
                    new_input.subject,
                    new_input.text,
                ),
            )

    @staticmethod
    def _complete_input(
        connection: psycopg.Connection[Any],
        request: CompletedTurnPersistenceRequest,
    ) -> None:
        """Set the turn's pending input to ``done``; no pending input aborts the commit."""
        completed = connection.execute(
            """
            UPDATE player_inputs
            SET status = 'done', turn_id = %s, updated_at = CURRENT_TIMESTAMP
            WHERE run_id = %s AND input_id = %s AND status = 'pending'
            """,
            (request.turn.id.value, request.run_id.value, request.input_id.value),
        )
        if completed.rowcount != 1:
            raise PersistenceConflictError(
                f"Die Eingabe läuft nicht oder existiert nicht: {request.input_id}"
            )

    def _persist_advanced_state(
        self,
        connection: psycopg.Connection[Any],
        current: GameState,
        updated: GameState,
    ) -> None:
        self._insert_revision(
            connection,
            current.run_id,
            updated.revision,
            previous=current.revision,
        )
        self.snapshot_writer.write(connection, updated)
        self._update_head(connection, current.run_id, updated.revision)

    @staticmethod
    def _insert_revision(
        connection: psycopg.Connection[Any],
        run_id: StableId,
        revision: StateRevision,
        *,
        previous: StateRevision | None,
    ) -> None:
        connection.execute(
            """
            INSERT INTO game_state_revisions (
                run_id, revision, previous_revision
            ) VALUES (%s, %s, %s)
            """,
            (
                run_id.value,
                revision.value,
                None if previous is None else previous.value,
            ),
        )

    @staticmethod
    def _current_revision(
        connection: psycopg.Connection[Any], run_id: StableId
    ) -> StateRevision:
        row = connection.execute(
            "SELECT current_revision FROM game_runs WHERE run_id = %s",
            (run_id.value,),
        ).fetchone()
        if row is None:
            raise PersistenceNotFoundError(f"Der GameRun existiert nicht: {run_id}")
        return StateRevision(int(row["current_revision"]))

    @classmethod
    def _locked_revision(
        cls, connection: psycopg.Connection[Any], run_id: StableId
    ) -> StateRevision:
        row = connection.execute(
            """
            SELECT current_revision FROM game_runs
            WHERE run_id = %s
            FOR UPDATE
            """,
            (run_id.value,),
        ).fetchone()
        if row is None:
            raise PersistenceNotFoundError(f"Der GameRun existiert nicht: {run_id}")
        return StateRevision(int(row["current_revision"]))

    @staticmethod
    def _require_current(
        current: StateRevision, expected: StateRevision
    ) -> None:
        if current != expected:
            raise PersistenceConflictError(
                "Der GameRun hat eine andere aktuelle Revision"
            )

    @staticmethod
    def _set_continuation_options(
        connection: psycopg.Connection[Any],
        run_id: StableId,
        options: tuple[str, ...],
    ) -> None:
        connection.execute(
            "UPDATE game_runs SET continuation_options = %s::jsonb WHERE run_id = %s",
            (json.dumps(list(options)), run_id.value),
        )

    @staticmethod
    def _update_head(
        connection: psycopg.Connection[Any],
        run_id: StableId,
        revision: StateRevision,
    ) -> None:
        connection.execute(
            """
            UPDATE game_runs
            SET current_revision = %s, updated_at = CURRENT_TIMESTAMP
            WHERE run_id = %s
            """,
            (revision.value, run_id.value),
        )
