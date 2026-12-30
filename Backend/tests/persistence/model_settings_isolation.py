"""Keep tests that touch ``llm_task_settings`` away from the shared dev data."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from story_game.infrastructure.persistence.postgres import PostgresConnectionFactory


@contextmanager
def parked_model_settings(connections: PostgresConnectionFactory) -> Iterator[None]:
    """Run with an empty ``llm_task_settings`` table, then put the real rows back.

    The table lives in the same database as the dev stack. Without this, a
    test that starts the app (which seeds the table from *its* ``llm.toml``)
    would leave foreign model references behind, and a test that expects the
    seed would see the developer's own rows.
    """
    with connections.connect() as connection:
        saved = connection.execute("SELECT * FROM llm_task_settings").fetchall()
        connection.execute("DELETE FROM llm_task_settings")
        connection.commit()
    try:
        yield
    finally:
        with connections.connect() as connection:
            connection.execute("DELETE FROM llm_task_settings")
            for row in saved:
                columns = ", ".join(row)
                placeholders = ", ".join(["%s"] * len(row))
                connection.execute(
                    f"INSERT INTO llm_task_settings ({columns}) VALUES ({placeholders})",
                    list(row.values()),
                )
            connection.commit()


_IMAGE_TABLES_CHILD_FIRST = (
    "image_generation_settings",
    "image_lora_models",
    "image_loras",
    "image_models",
    "scene_image_automation_setting",
    "image_account_selection",
    "image_accounts",
    "system_prompts",
)


@contextmanager
def parked_image_control(connections: PostgresConnectionFactory) -> Iterator[None]:
    """Run with empty catalog, setting and prompt tables, then put the real rows back.

    Tests that import a catalog or save an admin setting, automation rule, account or directive
    through the app must neither see nor leave behind the developer's own image control data.
    The rows wait in temporary tables of one held-open connection, so every column
    type comes back unchanged.
    """
    with connections.connect() as parking:
        for table in _IMAGE_TABLES_CHILD_FIRST:
            parking.execute(f"CREATE TEMP TABLE parked_{table} AS SELECT * FROM {table}")
        with connections.connect() as connection:
            for table in _IMAGE_TABLES_CHILD_FIRST:
                connection.execute(f"DELETE FROM {table}")
            connection.commit()
        try:
            yield
        finally:
            for table in _IMAGE_TABLES_CHILD_FIRST:
                parking.execute(f"DELETE FROM {table}")
            for table in reversed(_IMAGE_TABLES_CHILD_FIRST):
                parking.execute(f"INSERT INTO {table} SELECT * FROM parked_{table}")
            parking.commit()
