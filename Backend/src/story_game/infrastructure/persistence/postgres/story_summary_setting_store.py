"""PostgreSQL adapter for the global summary interval."""

from __future__ import annotations

import psycopg

from story_game.application.story_summary import (
    StorySummarySetting,
    StorySummarySettingReader,
    StorySummarySettingWriter,
    StorySummaryStoreError,
)

from .connection import PostgresConnectionFactory


class PostgresStorySummarySettingStore(
    StorySummarySettingReader, StorySummarySettingWriter
):
    def __init__(self, connections: PostgresConnectionFactory) -> None:
        self._connections = connections

    def load(self) -> StorySummarySetting | None:
        try:
            with self._connections.connect() as connection:
                row = connection.execute(
                    "SELECT turn_interval, updated_at, updated_by"
                    " FROM story_summary_setting"
                ).fetchone()
        except psycopg.Error as error:
            raise StorySummaryStoreError(
                "Die Einstellung zur Zusammenfassung konnte nicht gelesen werden"
            ) from error
        if row is None:
            return None
        return StorySummarySetting(
            row["turn_interval"], row["updated_at"], row["updated_by"]
        )

    def save(self, setting: StorySummarySetting) -> StorySummarySetting:
        try:
            with self._connections.connect() as connection:
                with connection.transaction():
                    connection.execute(
                        """
                        INSERT INTO story_summary_setting (
                            id, turn_interval, updated_at, updated_by
                        ) VALUES (TRUE, %s, %s, %s)
                        ON CONFLICT (id) DO UPDATE SET
                            turn_interval = EXCLUDED.turn_interval,
                            updated_at = EXCLUDED.updated_at,
                            updated_by = EXCLUDED.updated_by
                        """,
                        (setting.interval, setting.updated_at, setting.updated_by),
                    )
        except psycopg.Error as error:
            raise StorySummaryStoreError(
                "Die Einstellung zur Zusammenfassung konnte nicht gespeichert werden"
            ) from error
        return setting


__all__ = ["PostgresStorySummarySettingStore"]
