from __future__ import annotations

from datetime import UTC, datetime

import pytest

pytest.importorskip("psycopg")

from story_game.application.turn_schedule import (  # noqa: E402
    MAX_PARALLEL_CALLS,
    MIN_PARALLEL_CALLS,
    TurnScheduleSetting,
    TurnScheduleStoreError,
)
from tests.persistence.test_postgres_persistence import postgres_store  # noqa: E402,F401

EDITED = datetime(2026, 12, 26, 12, tzinfo=UTC)


@pytest.fixture
def schedule_store(postgres_store):  # noqa: F811
    """The store on an empty table; the developer's own row is put back after."""
    from story_game.infrastructure.persistence.postgres import PostgresTurnScheduleStore

    _, connections = postgres_store
    columns = (
        "id",
        "max_parallel_calls",
        "summary_alongside_extraction",
        "updated_at",
        "updated_by",
    )
    with connections.connect() as connection:
        saved = connection.execute("SELECT * FROM turn_schedule_setting").fetchall()
        connection.execute("DELETE FROM turn_schedule_setting")
        connection.commit()
    try:
        yield PostgresTurnScheduleStore(connections)
    finally:
        with connections.connect() as connection:
            connection.execute("DELETE FROM turn_schedule_setting")
            for row in saved:
                connection.execute(
                    f"INSERT INTO turn_schedule_setting ({', '.join(columns)})"
                    " VALUES (%s, %s, %s, %s, %s)",
                    [row[column] for column in columns],
                )
            connection.commit()


def test_an_empty_table_has_no_stored_setting(schedule_store) -> None:
    assert schedule_store.load() is None


def test_saving_twice_keeps_one_row_with_the_latest_values(schedule_store) -> None:
    schedule_store.save(TurnScheduleSetting(MIN_PARALLEL_CALLS, True, EDITED, "testadmin"))
    latest = TurnScheduleSetting(MAX_PARALLEL_CALLS, False, EDITED, "otheradmin")
    schedule_store.save(latest)

    assert schedule_store.load() == latest


def test_the_database_refuses_a_number_outside_the_limits(schedule_store) -> None:
    with pytest.raises(TurnScheduleStoreError):
        schedule_store.save(
            TurnScheduleSetting(MAX_PARALLEL_CALLS + 1, True, EDITED, "testadmin")
        )
