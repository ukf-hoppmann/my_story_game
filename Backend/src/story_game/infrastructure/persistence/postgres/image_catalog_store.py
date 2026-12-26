"""PostgreSQL adapter for the image catalog (models, LoRAs, their pairing)."""

from __future__ import annotations

import json

import psycopg

from datetime import datetime

from story_game.application.image_catalog import (
    CatalogUpsertCounts,
    ImageCatalogData,
    ImageCatalogReader,
    ImageCatalogStoreError,
    ImageCatalogWriter,
    ImageLoraEntry,
    ImageModelEntry,
    PromptStyle,
)

from .connection import PostgresConnectionFactory


class PostgresImageCatalogStore(ImageCatalogReader, ImageCatalogWriter):
    def __init__(self, connections: PostgresConnectionFactory) -> None:
        self._connections = connections

    def list_models(self) -> tuple[ImageModelEntry, ...]:
        try:
            with self._connections.connect() as connection:
                rows = connection.execute(
                    "SELECT * FROM image_models ORDER BY model_key"
                ).fetchall()
        except psycopg.Error as error:
            raise ImageCatalogStoreError("Die Bildmodelle konnten nicht gelesen werden") from error
        return tuple(
            ImageModelEntry(
                key=row["model_key"],
                name=row["name"],
                adapter_name=row["adapter_name"],
                prompt_style=PromptStyle(row["prompt_style"]),
                lora_kind=row["lora_kind"],
                steps=row["steps"],
                guidance=row["guidance"],
                capabilities=tuple(row["capabilities"]),
            )
            for row in rows
        )

    def list_loras(self) -> tuple[ImageLoraEntry, ...]:
        try:
            with self._connections.connect() as connection:
                rows = connection.execute(
                    "SELECT * FROM image_loras ORDER BY kind, lora_group, label, file"
                ).fetchall()
                pairs = connection.execute(
                    "SELECT lora_file, model_key FROM image_lora_models ORDER BY model_key"
                ).fetchall()
        except psycopg.Error as error:
            raise ImageCatalogStoreError("Die LoRAs konnten nicht gelesen werden") from error
        models: dict[str, list[str]] = {}
        for pair in pairs:
            models.setdefault(pair["lora_file"], []).append(pair["model_key"])
        return tuple(
            ImageLoraEntry(
                file=row["file"],
                label=row["label"],
                kind=row["kind"],
                strength=row["strength"],
                model_keys=tuple(models.get(row["file"], ())),
                group=row["lora_group"],
                min_strength=row["min_strength"],
                max_strength=row["max_strength"],
                trigger_words=tuple(row["trigger_words"]),
                sensitive=row["sensitive"],
                description=row["description"],
                assistant_notes=row["assistant_notes"],
                source_name=row["source_name"],
            )
            for row in rows
        )

    def upsert(self, data: ImageCatalogData, now: datetime) -> CatalogUpsertCounts:
        try:
            with self._connections.connect() as connection:
                with connection.transaction():
                    models_added = models_updated = loras_added = loras_updated = 0
                    for model in data.models:
                        inserted = connection.execute(
                            """
                            INSERT INTO image_models (
                                model_key, name, adapter_name, prompt_style, lora_kind,
                                steps, guidance, capabilities, updated_at
                            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s)
                            ON CONFLICT (model_key) DO UPDATE SET
                                name = EXCLUDED.name,
                                adapter_name = EXCLUDED.adapter_name,
                                prompt_style = EXCLUDED.prompt_style,
                                lora_kind = EXCLUDED.lora_kind,
                                steps = EXCLUDED.steps,
                                guidance = EXCLUDED.guidance,
                                capabilities = EXCLUDED.capabilities,
                                updated_at = EXCLUDED.updated_at
                            RETURNING (xmax = 0) AS inserted
                            """,
                            (
                                model.key,
                                model.name,
                                model.adapter_name,
                                model.prompt_style.value,
                                model.lora_kind,
                                model.steps,
                                model.guidance,
                                json.dumps(list(model.capabilities)),
                                now,
                            ),
                        ).fetchone()
                        assert inserted is not None  # upsert ... RETURNING
                        if inserted["inserted"]:
                            models_added += 1
                        else:
                            models_updated += 1
                    for lora in data.loras:
                        inserted = connection.execute(
                            """
                            INSERT INTO image_loras (
                                file, label, source_name, lora_group, kind, strength,
                                min_strength, max_strength, trigger_words, sensitive,
                                description, assistant_notes, updated_at
                            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s, %s, %s, %s)
                            ON CONFLICT (file) DO UPDATE SET
                                label = EXCLUDED.label,
                                source_name = EXCLUDED.source_name,
                                lora_group = EXCLUDED.lora_group,
                                kind = EXCLUDED.kind,
                                strength = EXCLUDED.strength,
                                min_strength = EXCLUDED.min_strength,
                                max_strength = EXCLUDED.max_strength,
                                trigger_words = EXCLUDED.trigger_words,
                                sensitive = EXCLUDED.sensitive,
                                description = EXCLUDED.description,
                                assistant_notes = EXCLUDED.assistant_notes,
                                updated_at = EXCLUDED.updated_at
                            RETURNING (xmax = 0) AS inserted
                            """,
                            (
                                lora.file,
                                lora.label,
                                lora.source_name,
                                lora.group,
                                lora.kind,
                                lora.strength,
                                lora.min_strength,
                                lora.max_strength,
                                json.dumps(list(lora.trigger_words)),
                                lora.sensitive,
                                lora.description,
                                lora.assistant_notes,
                                now,
                            ),
                        ).fetchone()
                        assert inserted is not None  # upsert ... RETURNING
                        if inserted["inserted"]:
                            loras_added += 1
                        else:
                            loras_updated += 1
                        connection.execute(
                            "DELETE FROM image_lora_models WHERE lora_file = %s", (lora.file,)
                        )
                        for model_key in lora.model_keys:
                            connection.execute(
                                "INSERT INTO image_lora_models (lora_file, model_key) VALUES (%s, %s)",
                                (lora.file, model_key),
                            )
        except psycopg.Error as error:
            raise ImageCatalogStoreError("Der Bildkatalog konnte nicht gespeichert werden") from error
        return CatalogUpsertCounts(models_added, models_updated, loras_added, loras_updated)


__all__ = ["PostgresImageCatalogStore"]
