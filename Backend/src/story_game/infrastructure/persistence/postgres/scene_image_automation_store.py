"""PostgreSQL adapter for the global scene-image automation setting."""

from __future__ import annotations

import psycopg

from story_game.application.scene_image_automation import (
    SceneImageAutomationSetting,
    SceneImageAutomationSettingReader,
    SceneImageAutomationSettingWriter,
    SceneImageAutomationStoreError,
)

from .connection import PostgresConnectionFactory


class PostgresSceneImageAutomationStore(
    SceneImageAutomationSettingReader, SceneImageAutomationSettingWriter
):
    def __init__(self, connections: PostgresConnectionFactory) -> None:
        self._connections = connections

    def load(self) -> SceneImageAutomationSetting | None:
        try:
            with self._connections.connect() as connection:
                row = connection.execute(
                    "SELECT enabled, every_turns, updated_at, updated_by"
                    " FROM scene_image_automation_setting"
                ).fetchone()
        except psycopg.Error as error:
            raise SceneImageAutomationStoreError(
                "Die Einstellung für automatische Szenenbilder konnte nicht gelesen werden"
            ) from error
        if row is None:
            return None
        return SceneImageAutomationSetting(
            row["enabled"], row["every_turns"], row["updated_at"], row["updated_by"]
        )

    def save(self, setting: SceneImageAutomationSetting) -> SceneImageAutomationSetting:
        try:
            with self._connections.connect() as connection:
                with connection.transaction():
                    connection.execute(
                        """
                        INSERT INTO scene_image_automation_setting (
                            id, enabled, every_turns, updated_at, updated_by
                        ) VALUES (TRUE, %s, %s, %s, %s)
                        ON CONFLICT (id) DO UPDATE SET
                            enabled = EXCLUDED.enabled,
                            every_turns = EXCLUDED.every_turns,
                            updated_at = EXCLUDED.updated_at,
                            updated_by = EXCLUDED.updated_by
                        """,
                        (
                            setting.enabled,
                            setting.every_turns,
                            setting.updated_at,
                            setting.updated_by,
                        ),
                    )
        except psycopg.Error as error:
            raise SceneImageAutomationStoreError(
                "Die Einstellung für automatische Szenenbilder konnte nicht gespeichert werden"
            ) from error
        return setting


__all__ = ["PostgresSceneImageAutomationStore"]
