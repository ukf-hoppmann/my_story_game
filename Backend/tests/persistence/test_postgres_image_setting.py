from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

pytest.importorskip("psycopg")

from story_game.application.image_catalog import (  # noqa: E402
    ImageGenerationSetting,
    NewImageGenerationSettingVersion,
    SelectedLora,
)
from story_game.domain import StableId  # noqa: E402
from tests.persistence.test_postgres_persistence import postgres_store  # noqa: E402,F401

START = datetime(2026, 12, 17, 12, tzinfo=UTC)


@pytest.fixture
def settings(postgres_store):  # noqa: F811
    from story_game.infrastructure.persistence.postgres import PostgresImageGenerationSettingStore

    _, connections = postgres_store
    with connections.connect() as connection:
        saved = connection.execute("SELECT * FROM image_generation_settings").fetchall()
        connection.execute("DELETE FROM image_generation_settings")
        connection.commit()
    try:
        yield PostgresImageGenerationSettingStore(connections)
    finally:
        with connections.connect() as connection:
            connection.execute("DELETE FROM image_generation_settings")
            for row in saved:
                columns = ", ".join(row)
                marks = ", ".join(["%s"] * len(row))
                values = [
                    __import__("json").dumps(v) if k == "loras" else v for k, v in row.items()
                ]
                connection.execute(
                    f"INSERT INTO image_generation_settings ({columns}) VALUES ({marks})", values
                )
            connection.commit()


def new(minutes: int, **fields) -> NewImageGenerationSettingVersion:
    return NewImageGenerationSettingVersion(
        StableId.new(),
        ImageGenerationSetting(**{"model_key": "m.modal", **fields}),
        START + timedelta(minutes=minutes),
        "admin",
    )


def test_nothing_is_active_before_the_first_version(settings) -> None:
    assert settings.active() is None
    assert settings.history() == ()


def test_a_version_roundtrips_with_the_order_of_the_loras(settings) -> None:
    loras = (SelectedLora("z.safetensors", 0.7, ("hat", "cat")), SelectedLora("a.safetensors", 1.25))
    created = settings.append(
        new(
            0,
            loras=loras,
            max_loras=4,
            refine_enabled=True,
            refine_model_key="r.modal",
            refine_strength=0.5,
            negative_prompt="bad",
            refine_negative_prompt="worse",
        )
    )

    stored = settings.active()

    assert stored == created and stored.is_active
    assert stored.setting.loras == loras
    assert (stored.setting.max_loras, stored.setting.refine_model_key) == (4, "r.modal")
    assert (stored.setting.negative_prompt, stored.setting.refine_negative_prompt) == ("bad", "worse")
    assert stored.created_by == "admin"


def test_a_new_version_replaces_the_active_one_and_keeps_the_history(settings) -> None:
    first = settings.append(new(0))
    second = settings.append(new(1, refine_strength=0.6))

    assert settings.active().version_id == second.version_id
    history = settings.history()
    assert [v.version_id for v in history] == [second.version_id, first.version_id]
    assert [v.is_active for v in history] == [True, False]
