"""Die Welt eines gespeicherten Zugs, nur lesend.

``WorldSource`` ist die schmale Schnittstelle des Tools zur Spieldatenbank;
Tests setzen ein Doppel ein. ``PostgresWorldSource`` benutzt die Klassen des
Backends (Snapshot-Leser, Spiel-Store, Eingaben-Store, Prompt-Katalog) über
eine schreibgeschützte Verbindung.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol

from story_game.application.llm import PromptPackageCatalog
from story_game.domain import GameState, StableId, StateRevision


@dataclass(frozen=True, slots=True)
class StoredInput:
    text: str | None
    issuer: str
    subject: str


@dataclass(frozen=True, slots=True)
class CommittedTurn:
    based_on: int
    resulting: int


class WorldSource(Protocol):
    def load_state(self, run_id: str, revision: int) -> GameState: ...

    def load_input(self, run_id: str, input_id: str) -> StoredInput: ...

    def controlled_ids(self, run_id: str, issuer: str, subject: str) -> tuple[StableId, ...]: ...

    def revision_before(self, run_id: str, moment: datetime) -> int | None:
        """Jüngste Revision des Laufs, die vor ``moment`` festgeschrieben war."""
        ...

    def committed_turn(self, run_id: str, input_id: str) -> CommittedTurn | None:
        """Basis- und Folgerevision des Zugs der Eingabe; ``None``, wenn nicht festgeschrieben."""
        ...

    def prompt_catalog(self) -> PromptPackageCatalog: ...


class PostgresWorldSource:
    def __init__(self, dsn: str) -> None:
        from story_game.infrastructure.persistence.postgres import (
            DbPromptPackageCatalog,
            PostgresGameStore,
            PostgresPlayerInputStore,
            PostgresPromptStore,
        )
        from story_game.infrastructure.persistence.postgres.connection import (
            PostgresConnectionFactory,
        )

        class ReadOnlyConnections(PostgresConnectionFactory):
            def connect(self) -> Any:
                connection = super().connect()
                connection.read_only = True
                return connection

        self._connections = ReadOnlyConnections(dsn)
        self._store = PostgresGameStore(self._connections)
        self._inputs = PostgresPlayerInputStore(self._connections)
        self._catalog = DbPromptPackageCatalog(PostgresPromptStore(self._connections))

    @property
    def connections(self) -> Any:
        return self._connections

    def load_state(self, run_id: str, revision: int) -> GameState:
        return self._store.load_state(StableId.parse(run_id), revision=StateRevision(revision))

    def load_input(self, run_id: str, input_id: str) -> StoredInput:
        stored = self._inputs.get(StableId.parse(run_id), StableId.parse(input_id))
        return StoredInput(stored.text, stored.issuer, stored.subject)

    def controlled_ids(self, run_id: str, issuer: str, subject: str) -> tuple[StableId, ...]:
        run = self._store.load_run(StableId.parse(run_id))
        for member in run.members:
            if member.identity == (issuer, subject):
                return member.controlled_entity_ids
        return ()

    def revision_before(self, run_id: str, moment: datetime) -> int | None:
        with self._connections.connect() as connection:
            row = connection.execute(
                "SELECT max(revision) AS revision FROM game_state_revisions "
                "WHERE run_id = %s AND committed_at <= %s",
                (run_id, moment),
            ).fetchone()
        return None if row is None or row["revision"] is None else int(row["revision"])

    def committed_turn(self, run_id: str, input_id: str) -> CommittedTurn | None:
        with self._connections.connect() as connection:
            row = connection.execute(
                "SELECT t.based_on_revision, t.resulting_revision FROM player_inputs i "
                "JOIN story_turns t ON t.run_id = i.run_id AND t.turn_id = i.turn_id "
                "WHERE i.run_id = %s AND i.input_id = %s",
                (run_id, input_id),
            ).fetchone()
        if row is None:
            return None
        return CommittedTurn(int(row["based_on_revision"]), int(row["resulting_revision"]))

    def prompt_catalog(self) -> PromptPackageCatalog:
        return self._catalog
