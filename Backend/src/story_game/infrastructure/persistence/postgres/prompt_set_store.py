"""PostgreSQL adapter for the admin's choice of the active prompt set."""

from __future__ import annotations

from datetime import UTC, datetime

import psycopg

from story_game.application.prompt_sets import (
    DEFAULT_PROMPT_SET,
    ActivePromptSetReader,
    ActivePromptSetWriter,
    PromptSetStoreError,
)

from .connection import PostgresConnectionFactory


class PostgresActivePromptSetStore(ActivePromptSetReader, ActivePromptSetWriter):
    def __init__(self, connections: PostgresConnectionFactory) -> None:
        self._connections = connections

    def active_label(self) -> str:
        try:
            with self._connections.connect() as connection:
                row = connection.execute("SELECT label FROM active_prompt_set").fetchone()
        except psycopg.Error as error:
            raise PromptSetStoreError("Der aktive Prompt-Satz konnte nicht gelesen werden") from error
        return DEFAULT_PROMPT_SET if row is None else str(row["label"])

    def set_active_label(self, label: str, editor: str) -> None:
        try:
            with self._connections.connect() as connection:
                with connection.transaction():
                    connection.execute(
                        """
                        INSERT INTO active_prompt_set (id, label, updated_at, updated_by)
                        VALUES (TRUE, %s, %s, %s)
                        ON CONFLICT (id) DO UPDATE SET
                            label = EXCLUDED.label,
                            updated_at = EXCLUDED.updated_at,
                            updated_by = EXCLUDED.updated_by
                        """,
                        (label, datetime.now(UTC), editor),
                    )
        except psycopg.Error as error:
            raise PromptSetStoreError(
                "Der aktive Prompt-Satz konnte nicht gespeichert werden"
            ) from error


__all__ = ["PostgresActivePromptSetStore"]
