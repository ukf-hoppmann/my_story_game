"""Stages of a goal per revision, and the migration of goals without stages."""

from __future__ import annotations

import shutil
from dataclasses import replace
from pathlib import Path
from uuid import uuid4

import pytest

psycopg = pytest.importorskip("psycopg")

from story_game.domain import (  # noqa: E402
    Goal,
    GoalKind,
    GoalStage,
    GoalStageEntry,
    GoalStatus,
    StorySequence,
)
from story_game.infrastructure.persistence.postgres import (  # noqa: E402
    PostgresConnectionFactory,
    PostgresGameStore,
    PostgresSchemaMigrator,
)
from tests.ids import sid  # noqa: E402
from tests.persistence.test_postgres_persistence import (  # noqa: E402
    POSTGRES_DSN,
    _delete_run,
    initial,
    postgres_store,  # noqa: F401
)


def _entry(name: str, turn: int) -> GoalStageEntry:
    return GoalStageEntry(name, StorySequence(turn))


def test_stages_and_entries_roundtrip_in_their_order(postgres_store) -> None:
    store, connections = postgres_store
    run_id = sid(f"integration-{uuid4()}")
    run, state = initial(run_id)
    goals = (
        Goal(
            sid("counting"),
            GoalKind.MAIN,
            "Vertrauen gewinnen",
            "Beschreibung",
            stages=(
                GoalStage(
                    "Kleine Aufträge", 3, (_entry("Zaun", 1), _entry("Dach", 2))
                ),
                GoalStage("Großer Auftrag", 1),
            ),
        ),
        Goal(
            sid("done"),
            GoalKind.SIDE,
            "Alt",
            "Vorbei",
            GoalStatus.COMPLETED,
            ended_at=StorySequence(3),
        ),
    )
    state = replace(state, world=replace(state.world, goals=goals))

    try:
        store.create(run, state)

        assert store.load_state(run_id) == state
    finally:
        _delete_run(connections, run_id)


def test_migration_028_gives_every_goal_one_stage(
    postgres_store, tmp_path: Path
) -> None:
    _, connections = postgres_store
    schema = f"migration_test_{uuid4().hex[:8]}"
    with connections.connect() as connection:
        connection.execute(f"CREATE SCHEMA {schema}")
        connection.commit()
    scoped = PostgresConnectionFactory(
        f"{POSTGRES_DSN}{'&' if '?' in POSTGRES_DSN else '?'}options=-csearch_path%3D{schema}"
    )
    migrator = PostgresSchemaMigrator(scoped)
    old = tmp_path / "old"
    old.mkdir()
    try:
        for path in Path(migrator.migration_directory).glob("*.sql"):
            # 031 and 032 only add what the store always writes.
            version = int(path.name.split("_", 1)[0])
            if version < 28 or version in (31, 32):
                shutil.copy(path, old / path.name)
        PostgresSchemaMigrator(scoped, old).migrate()
        run_id = sid(f"legacy-{uuid4()}")
        run, state = initial(run_id)
        # The store of today writes the new tables, so the old rows go in by hand.
        PostgresGameStore(scoped).create(run, replace(state, world=replace(state.world, goals=())))
        with scoped.connect() as connection:
            for position, (title, status, ended_at) in enumerate(
                [("Offen", "open", None), ("Erledigt", "completed", 4),
                 ("Gescheitert", "failed", 2), ("Aufgegeben", "abandoned", 3)]
            ):
                connection.execute(
                    "INSERT INTO world_goals (run_id, revision, position, goal_id,"
                    " kind, title, description, status, ended_at)"
                    " VALUES (%s, 1, %s, %s, 'side', %s, 'B', %s, %s)",
                    (run_id.value, position, sid(title).value, title, status, ended_at),
                )
            connection.commit()

        migrator.migrate()

        goals = PostgresGameStore(scoped).load_state(run_id).world.goals
        assert [goal.stages for goal in goals] == [
            (GoalStage("Offen", 1),),
            (GoalStage("Erledigt", 1, (_entry("Erledigt", 4),)),),
            (GoalStage("Gescheitert", 1),),
            (GoalStage("Aufgegeben", 1),),
        ]
    finally:
        with connections.connect() as connection:
            connection.execute(f"DROP SCHEMA {schema} CASCADE")
            connection.commit()
