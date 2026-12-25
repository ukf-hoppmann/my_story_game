from __future__ import annotations

from datetime import UTC, datetime

import pytest

pytest.importorskip("psycopg")

from story_game.application.scene_image_automation import (  # noqa: E402
    SceneImageAutomationSetting,
)
from tests.persistence.test_postgres_persistence import postgres_store  # noqa: E402,F401

EDITED = datetime(2026, 12, 25, 12, tzinfo=UTC)


@pytest.fixture
def automation_store(postgres_store):  # noqa: F811
    """The store on an empty table; the developer's own row is put back after."""
    from story_game.infrastructure.persistence.postgres import (
        PostgresSceneImageAutomationStore,
    )

    _, connections = postgres_store
    with connections.connect() as connection:
        saved = connection.execute("SELECT * FROM scene_image_automation_setting").fetchall()
        connection.execute("DELETE FROM scene_image_automation_setting")
        connection.commit()
    try:
        yield PostgresSceneImageAutomationStore(connections)
    finally:
        with connections.connect() as connection:
            connection.execute("DELETE FROM scene_image_automation_setting")
            for row in saved:
                connection.execute(
                    "INSERT INTO scene_image_automation_setting"
                    " (id, enabled, every_turns, updated_at, updated_by)"
                    " VALUES (%s, %s, %s, %s, %s)",
                    (
                        row["id"],
                        row["enabled"],
                        row["every_turns"],
                        row["updated_at"],
                        row["updated_by"],
                    ),
                )
            connection.commit()


def test_an_empty_table_has_no_stored_setting(automation_store) -> None:
    assert automation_store.load() is None


def test_saving_twice_keeps_one_row_with_the_latest_values(automation_store) -> None:
    automation_store.save(SceneImageAutomationSetting(True, 3, EDITED, "testadmin"))
    automation_store.save(SceneImageAutomationSetting(False, 7, EDITED, "otheradmin"))

    assert automation_store.load() == SceneImageAutomationSetting(False, 7, EDITED, "otheradmin")
