"""The summary interval and the segment chain against PostgreSQL."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from uuid import uuid4

import pytest

pytest.importorskip("psycopg")

from story_game.application import Failure, Success  # noqa: E402
from story_game.application.llm import LLMError, LLMErrorKind, StorySummaryText  # noqa: E402
from story_game.application.play_story_turn import PlayStoryTurnRequest  # noqa: E402
from story_game.application.story_summary import StorySummarySetting  # noqa: E402
from story_game.domain import GameRunStatus  # noqa: E402
from tests.application.test_play_story_turn import INITIATOR, workflow  # noqa: E402
from tests.application.world_tracking_double import FixedWorldTrackingPolicy  # noqa: E402
from tests.ids import sid  # noqa: E402
from tests.persistence.test_postgres_persistence import (  # noqa: E402,F401
    _delete_run,
    initial,
    postgres_store,
)

EDITED = datetime(2026, 12, 26, 12, tzinfo=UTC)


@pytest.fixture
def setting_store(postgres_store):  # noqa: F811
    """The store on an empty table; the developer's own row is put back after."""
    from story_game.infrastructure.persistence.postgres import (
        PostgresStorySummarySettingStore,
    )

    _, connections = postgres_store
    with connections.connect() as connection:
        saved = connection.execute("SELECT * FROM story_summary_setting").fetchall()
        connection.execute("DELETE FROM story_summary_setting")
        connection.commit()
    try:
        yield PostgresStorySummarySettingStore(connections)
    finally:
        with connections.connect() as connection:
            connection.execute("DELETE FROM story_summary_setting")
            for row in saved:
                connection.execute(
                    "INSERT INTO story_summary_setting"
                    " (id, turn_interval, updated_at, updated_by)"
                    " VALUES (%s, %s, %s, %s)",
                    (row["id"], row["turn_interval"], row["updated_at"], row["updated_by"]),
                )
            connection.commit()


def test_an_empty_table_has_no_stored_setting(setting_store) -> None:
    assert setting_store.load() is None


def test_saving_twice_keeps_one_row_with_the_latest_value(setting_store) -> None:
    setting_store.save(StorySummarySetting(1, EDITED, "testadmin"))
    setting_store.save(StorySummarySetting(20, EDITED, "otheradmin"))

    assert setting_store.load() == StorySummarySetting(20, EDITED, "otheradmin")


class PostgresTurnStore:
    """The three things a turn needs, on the real adapters."""

    def __init__(self, store, inputs) -> None:
        self.load_run = store.load_run
        self.load_state = store.load_state
        self.commit_turn = store.commit_turn
        self.inputs = inputs


class FailingSecondSummary:
    def __init__(self) -> None:
        self.calls = 0

    def summarize(self, call):
        self.calls += 1
        if self.calls == 2:
            return Failure(LLMError(LLMErrorKind.TIMEOUT, "zu langsam", True))
        return Success(StorySummaryText(f"Absatz {self.calls}"))


def test_the_chain_survives_a_failed_summary_and_a_new_interval(
    postgres_store,  # noqa: F811
) -> None:
    from story_game.infrastructure.persistence.postgres import PostgresPlayerInputStore

    store, connections = postgres_store
    run_id = sid(f"summary-{uuid4()}")
    run, state = initial(run_id)
    store.create(replace(run, status=GameRunStatus.ACTIVE), state)
    turn_store = PostgresTurnStore(store, PostgresPlayerInputStore(connections))
    summary = FailingSecondSummary()
    ids = iter(sid(f"{run_id}-{number}") for number in range(1, 1000))
    try:
        # Turn 2 fails its summary; the interval then grows from 1 to 2 and shrinks again.
        for number, interval in enumerate((1, 1, 1, 2, 2, 1), start=1):
            input_id = sid(f"{run_id}-input-{number}")
            operation, _ = workflow(
                store=turn_store,
                summary_port=summary,
                summary_interval=interval,
                world_tracking=FixedWorldTrackingPolicy(False),
                input_id=input_id,
                new_ids=ids,
                run_id=run_id,
            )
            result = operation.apply(PlayStoryTurnRequest(run_id, INITIATOR, input_id))
            assert isinstance(result, Success), result

        segments = [
            (segment.from_sequence.value, segment.through_sequence.value)
            for segment in store.load_state(run_id).story.summaries
        ]
        assert segments == [(1, 1), (2, 3), (4, 5), (6, 6)]
    finally:
        _delete_run(connections, run_id)
