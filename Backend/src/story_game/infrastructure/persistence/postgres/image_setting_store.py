"""PostgreSQL adapter for the versioned image-generation setting."""

from __future__ import annotations

import json
from typing import Any

import psycopg

from story_game.application.image_catalog import (
    ImageGenerationSetting,
    ImageGenerationSettingReader,
    ImageGenerationSettingVersion,
    ImageGenerationSettingWriter,
    ImageSettingStoreError,
    NewImageGenerationSettingVersion,
    SelectedLora,
)
from story_game.domain import StableId

from .connection import PostgresConnectionFactory

_COLUMNS = """
    version_id, model_key, loras, max_loras, refine_enabled, refine_model_key,
    refine_strength, negative_prompt, refine_negative_prompt, created_at,
    created_by, is_active
"""


class PostgresImageGenerationSettingStore(
    ImageGenerationSettingReader, ImageGenerationSettingWriter
):
    def __init__(self, connections: PostgresConnectionFactory) -> None:
        self._connections = connections

    def active(self) -> ImageGenerationSettingVersion | None:
        rows = self._query(
            f"SELECT {_COLUMNS} FROM image_generation_settings WHERE is_active",
            "Die Bildeinstellung konnte nicht gelesen werden",
        )
        return rows[0] if rows else None

    def history(self) -> tuple[ImageGenerationSettingVersion, ...]:
        return self._query(
            f"SELECT {_COLUMNS} FROM image_generation_settings ORDER BY created_at DESC, is_active DESC",
            "Der Verlauf der Bildeinstellung konnte nicht gelesen werden",
        )

    def append(self, new: NewImageGenerationSettingVersion) -> ImageGenerationSettingVersion:
        setting = new.setting
        try:
            with self._connections.connect() as connection:
                with connection.transaction():
                    connection.execute(
                        "UPDATE image_generation_settings SET is_active = FALSE WHERE is_active"
                    )
                    row = connection.execute(
                        f"""
                        INSERT INTO image_generation_settings (
                            version_id, model_key, loras, max_loras, refine_enabled,
                            refine_model_key, refine_strength, negative_prompt,
                            refine_negative_prompt, created_at, created_by, is_active
                        ) VALUES (%s, %s, %s::jsonb, %s, %s, %s, %s, %s, %s, %s, %s, TRUE)
                        RETURNING {_COLUMNS}
                        """,
                        (
                            new.version_id.value,
                            setting.model_key,
                            json.dumps(
                                [
                                    {"file": lora.file, "weight": lora.weight, "trigger_words": list(lora.trigger_words)}
                                    for lora in setting.loras
                                ]
                            ),
                            setting.max_loras,
                            setting.refine_enabled,
                            setting.refine_model_key,
                            setting.refine_strength,
                            setting.negative_prompt,
                            setting.refine_negative_prompt,
                            new.created_at,
                            new.created_by,
                        ),
                    ).fetchone()
        except psycopg.Error as error:
            raise ImageSettingStoreError("Die Bildeinstellung konnte nicht gespeichert werden") from error
        assert row is not None
        return _version(row)

    def _query(self, sql: str, failure: str) -> tuple[ImageGenerationSettingVersion, ...]:
        try:
            with self._connections.connect() as connection:
                return tuple(_version(row) for row in connection.execute(sql).fetchall())
        except psycopg.Error as error:
            raise ImageSettingStoreError(failure) from error


def _version(row: dict[str, Any]) -> ImageGenerationSettingVersion:
    return ImageGenerationSettingVersion(
        version_id=StableId(row["version_id"]),
        setting=ImageGenerationSetting(
            model_key=row["model_key"],
            loras=tuple(SelectedLora(item["file"], float(item["weight"]), tuple(item.get("trigger_words", ())))
                for item in row["loras"]),
            max_loras=row["max_loras"],
            refine_enabled=row["refine_enabled"],
            refine_model_key=row["refine_model_key"],
            refine_strength=row["refine_strength"],
            negative_prompt=row["negative_prompt"],
            refine_negative_prompt=row["refine_negative_prompt"],
        ),
        created_at=row["created_at"],
        created_by=row["created_by"],
        is_active=bool(row["is_active"]),
    )


__all__ = ["PostgresImageGenerationSettingStore"]
