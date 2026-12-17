from __future__ import annotations

from datetime import UTC, datetime

import pytest

pytest.importorskip("psycopg")

from story_game.application.image_catalog import (  # noqa: E402
    ImageCatalogData,
    ImageLoraEntry,
    ImageModelEntry,
    PromptStyle,
)
from tests.persistence.test_postgres_persistence import postgres_store  # noqa: E402,F401

NOW = datetime(2026, 12, 17, 12, tzinfo=UTC)
LATER = datetime(2026, 12, 18, 12, tzinfo=UTC)


@pytest.fixture
def catalog(postgres_store):  # noqa: F811
    from story_game.infrastructure.persistence.postgres import PostgresImageCatalogStore

    _, connections = postgres_store
    with connections.connect() as connection:
        connection.execute("DELETE FROM image_lora_models")
        connection.execute("DELETE FROM image_loras")
        connection.execute("DELETE FROM image_models")
        connection.commit()
    yield PostgresImageCatalogStore(connections)
    with connections.connect() as connection:
        connection.execute("DELETE FROM image_lora_models")
        connection.execute("DELETE FROM image_loras")
        connection.execute("DELETE FROM image_models")
        connection.commit()


def model(key, style=PromptStyle.TAGS, **kwargs):
    return ImageModelEntry(key, f"Name {key}", f"adapter-{key}", style, **kwargs)


def lora(file, models, **kwargs):
    return ImageLoraEntry(file, kwargs.pop("label", file), kwargs.pop("kind", "sdxl"), 0.8, models, **kwargs)


def test_a_catalog_roundtrips_with_optional_fields(catalog) -> None:
    data = ImageCatalogData(
        (model("b.modal", lora_kind="sdxl", steps=30, guidance=5.0, capabilities=("sdxl_refine",)), model("a.modal", PromptStyle.SENTENCES)),
        (
            lora(
                "hat.safetensors",
                ("a.modal", "b.modal"),
                group="G",
                min_strength=0.5,
                max_strength=1.0,
                trigger_words=("hat", "cap"),
                sensitive=True,
                description="d",
                assistant_notes="n",
                source_name="s",
            ),
        ),
    )

    counts = catalog.upsert(data, NOW)

    assert (counts.models_added, counts.loras_added) == (2, 1)
    models = catalog.list_models()
    assert [m.key for m in models] == ["a.modal", "b.modal"]
    assert models[1] == data.models[0]
    assert catalog.list_loras() == data.loras


def test_a_second_upsert_updates_and_replaces_the_pairing(catalog) -> None:
    catalog.upsert(
        ImageCatalogData((model("a.modal"), model("b.modal")), (lora("x.safetensors", ("a.modal",)),)),
        NOW,
    )

    counts = catalog.upsert(
        ImageCatalogData(
            (model("a.modal", PromptStyle.SENTENCES),),
            (lora("x.safetensors", ("b.modal",), label="Neu"),),
        ),
        LATER,
    )

    assert (counts.models_added, counts.models_updated, counts.loras_updated) == (0, 1, 1)
    assert {m.key: m.prompt_style for m in catalog.list_models()}["a.modal"] is PromptStyle.SENTENCES
    (stored,) = catalog.list_loras()
    assert (stored.label, stored.model_keys) == ("Neu", ("b.modal",))


def test_entries_missing_in_a_later_file_stay(catalog) -> None:
    catalog.upsert(ImageCatalogData((model("a.modal"), model("b.modal")), ()), NOW)

    catalog.upsert(ImageCatalogData((model("a.modal"),), ()), LATER)

    assert [m.key for m in catalog.list_models()] == ["a.modal", "b.modal"]


def test_loras_are_ordered_by_kind_group_and_label(catalog) -> None:
    catalog.upsert(
        ImageCatalogData(
            (model("a.modal"),),
            (
                lora("3.safetensors", ("a.modal",), kind="z", label="A"),
                lora("2.safetensors", ("a.modal",), kind="a", group="b", label="A"),
                lora("1.safetensors", ("a.modal",), kind="a", group="a", label="Z"),
                lora("0.safetensors", ("a.modal",), kind="a", group="a", label="B"),
            ),
        ),
        NOW,
    )

    assert [l.file for l in catalog.list_loras()] == [
        "0.safetensors",
        "1.safetensors",
        "2.safetensors",
        "3.safetensors",
    ]


def test_a_failing_import_changes_nothing(catalog) -> None:
    from story_game.application.image_catalog import ImageCatalogStoreError

    broken = ImageCatalogData((model("a.modal"),), (lora("x.safetensors", ("missing.modal",)),))

    with pytest.raises(ImageCatalogStoreError):
        catalog.upsert(broken, NOW)

    assert catalog.list_models() == ()


def test_the_prompt_table_takes_image_styles_and_empty_directives_only(postgres_store) -> None:  # noqa: F811
    import psycopg

    _, connections = postgres_store

    def insert(kind: str, text: str, key: str) -> None:
        with connections.connect() as connection:
            connection.execute(
                """
                INSERT INTO system_prompts (
                    version_id, package_id, package_version, entry_kind, entry_key,
                    entry_text, sort_position, source, created_at, is_active
                ) VALUES (gen_random_uuid(), 'check.pkg', '1', %s, %s, %s, 0, 'ui', now(), FALSE)
                """,
                (kind, key, text),
            )

    try:
        insert("image_style", "Ein Stil.", "genre/a")
        insert("directive", "", "image_additions")
        with pytest.raises(psycopg.errors.CheckViolation):
            insert("task", "", "t")
        with pytest.raises(psycopg.errors.CheckViolation):
            insert("image_style", " ", "genre/b")
    finally:
        with connections.connect() as connection:
            connection.execute("DELETE FROM system_prompts WHERE package_id = 'check.pkg'")
