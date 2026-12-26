"""PostgreSQL adapter for the global turn schedule."""

from __future__ import annotations

import psycopg

from story_game.application.turn_schedule import (
    TurnScheduleSetting,
    TurnScheduleSettingReader,
    TurnScheduleSettingWriter,
    TurnScheduleStoreError,
)

from .connection import PostgresConnectionFactory


class PostgresTurnScheduleStore(TurnScheduleSettingReader, TurnScheduleSettingWriter):
    def __init__(self, connections: PostgresConnectionFactory) -> None:
        self._connections = connections

    def load(self) -> TurnScheduleSetting | None:
        try:
            with self._connections.connect() as connection:
                row = connection.execute(
                    "SELECT max_parallel_calls, summary_alongside_extraction,"
                    " updated_at, updated_by FROM turn_schedule_setting"
                ).fetchone()
        except psycopg.Error as error:
            raise TurnScheduleStoreError(
                "Die Einstellung zum Ablauf eines Zugs konnte nicht gelesen werden"
            ) from error
        if row is None:
            return None
        return TurnScheduleSetting(
            row["max_parallel_calls"],
            row["summary_alongside_extraction"],
            row["updated_at"],
            row["updated_by"],
        )

    def save(self, setting: TurnScheduleSetting) -> TurnScheduleSetting:
        try:
            with self._connections.connect() as connection:
                with connection.transaction():
                    connection.execute(
                        """
                        INSERT INTO turn_schedule_setting (
                            id, max_parallel_calls, summary_alongside_extraction,
                            updated_at, updated_by
                        ) VALUES (TRUE, %s, %s, %s, %s)
                        ON CONFLICT (id) DO UPDATE SET
                            max_parallel_calls = EXCLUDED.max_parallel_calls,
                            summary_alongside_extraction =
                                EXCLUDED.summary_alongside_extraction,
                            updated_at = EXCLUDED.updated_at,
                            updated_by = EXCLUDED.updated_by
                        """,
                        (
                            setting.max_parallel_calls,
                            setting.summary_alongside_extraction,
                            setting.updated_at,
                            setting.updated_by,
                        ),
                    )
        except psycopg.Error as error:
            raise TurnScheduleStoreError(
                "Die Einstellung zum Ablauf eines Zugs konnte nicht gespeichert werden"
            ) from error
        return setting


__all__ = ["PostgresTurnScheduleStore"]
