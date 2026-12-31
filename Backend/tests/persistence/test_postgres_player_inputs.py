from __future__ import annotations

import shutil
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest

psycopg = pytest.importorskip("psycopg")

from story_game.application.game_models import CompletedTurnPersistenceRequest  # noqa: E402
from story_game.application.player_input import (  # noqa: E402
    NewPlayerInput,
    PlayerInputFailure,
    PlayerInputStatus,
)
from story_game.domain import (  # noqa: E402
    ApprovedChangeSet,
    StableId,
    StateRevision,
    StorySequence,
    StoryTurn,
)
from story_game.infrastructure.persistence.errors import (  # noqa: E402
    PersistenceConflictError,
    PersistenceError,
    PersistenceNotFoundError,
)
from story_game.infrastructure.persistence.postgres import (  # noqa: E402
    PostgresConnectionFactory,
    PostgresGameStore,
    PostgresPlayerInputStore,
    PostgresSchemaMigrator,
)
from tests.ids import sid  # noqa: E402
from tests.persistence.test_postgres_persistence import (  # noqa: E402,F401
    POSTGRES_DSN,
    _delete_run,
    initial,
    postgres_store,
)

ISSUER = "https://identity.example/realms/story"


@pytest.fixture
def stores(postgres_store):  # noqa: F811
    store, connections = postgres_store
    return store, PostgresPlayerInputStore(connections), connections


@pytest.fixture
def run_id(stores):
    store, _, connections = stores
    run_id = sid(f"inputs-{uuid4()}")
    run, state = initial(run_id)
    store.create(run, state)
    yield run_id
    _delete_run(connections, run_id)


def new_input(run_id: StableId, text: str | None = "Ich gehe.") -> NewPlayerInput:
    return NewPlayerInput(sid(f"input-{uuid4()}"), run_id, ISSUER, "user-1", text)


def test_a_created_input_is_pending_and_can_be_read_back(stores, run_id) -> None:
    _, inputs, _ = stores
    new = new_input(run_id, "  Ich gehe in den Dungeon.  ")

    created = inputs.create_pending(new)

    assert created.status is PlayerInputStatus.PENDING
    assert created.text == "Ich gehe in den Dungeon."
    assert (created.issuer, created.subject) == (ISSUER, "user-1")
    assert created.failure is None and created.turn_id is None
    assert created.archived_at is None
    assert inputs.get(run_id, new.input_id) == created


def test_a_run_has_at_most_one_pending_input(stores, run_id) -> None:
    store, inputs, connections = stores
    inputs.create_pending(new_input(run_id))
    other_id = sid(f"inputs-{uuid4()}")
    other_run, other_state = initial(other_id)

    with pytest.raises(PersistenceConflictError):
        inputs.create_pending(new_input(run_id, "Noch eine."))

    try:
        store.create(other_run, other_state)
        inputs.create_pending(new_input(other_id))
    finally:
        _delete_run(connections, other_id)


def test_the_same_input_id_is_never_stored_twice(stores, run_id) -> None:
    _, inputs, _ = stores
    new = new_input(run_id)
    inputs.create_pending(new)
    inputs.mark_failed(run_id, new.input_id, PlayerInputFailure("model_failure", "x"))

    with pytest.raises(PersistenceConflictError):
        inputs.create_pending(new)


def test_an_input_for_an_unknown_run_is_not_found(stores) -> None:
    _, inputs, _ = stores

    with pytest.raises(PersistenceNotFoundError):
        inputs.create_pending(new_input(sid(f"missing-{uuid4()}")))


def test_marking_failed_stores_kind_message_and_timeout(stores, run_id) -> None:
    _, inputs, _ = stores
    new = new_input(run_id)
    inputs.create_pending(new)

    failed = inputs.mark_failed(
        run_id,
        new.input_id,
        PlayerInputFailure("model_timeout", "Zeitlimit erreicht", 600.0),
    )

    assert failed.status is PlayerInputStatus.FAILED
    assert failed.failure == PlayerInputFailure(
        "model_timeout", "Zeitlimit erreicht", 600.0
    )
    assert inputs.get(run_id, new.input_id) == failed
    assert failed.updated_at >= failed.created_at


def test_only_a_pending_input_can_be_marked_failed(stores, run_id) -> None:
    _, inputs, _ = stores
    new = new_input(run_id)
    inputs.create_pending(new)
    failure = PlayerInputFailure("model_failure", "kaputt")
    inputs.mark_failed(run_id, new.input_id, failure)

    with pytest.raises(PersistenceConflictError):
        inputs.mark_failed(run_id, new.input_id, failure)
    with pytest.raises(PersistenceNotFoundError):
        inputs.mark_failed(run_id, sid(f"nope-{uuid4()}"), failure)


def test_a_failed_input_frees_the_pending_slot(stores, run_id) -> None:
    _, inputs, _ = stores
    first = new_input(run_id)
    inputs.create_pending(first)
    inputs.mark_failed(run_id, first.input_id, PlayerInputFailure("model_failure", "x"))

    inputs.create_pending(new_input(run_id, "Zweiter Versuch."))


def test_getting_an_input_of_another_run_is_not_found(stores, run_id) -> None:
    _, inputs, _ = stores
    new = new_input(run_id)
    inputs.create_pending(new)

    with pytest.raises(PersistenceNotFoundError):
        inputs.get(sid(f"other-{uuid4()}"), new.input_id)


def test_open_input_is_the_latest_pending_or_failed_one(stores, run_id) -> None:
    _, inputs, connections = stores
    assert inputs.open_input(run_id) is None

    failed = new_input(run_id, "Erste.")
    inputs.create_pending(failed)
    inputs.mark_failed(run_id, failed.input_id, PlayerInputFailure("model_failure", "x"))
    assert inputs.open_input(run_id).input_id == failed.input_id

    pending = new_input(run_id, "Zweite.")
    inputs.create_pending(pending)
    assert inputs.open_input(run_id).input_id == pending.input_id

    with connections.connect() as connection:
        connection.execute(
            "UPDATE player_inputs SET status = 'archived', error_kind = NULL,"
            " error_message = NULL, archived_at = CURRENT_TIMESTAMP"
            " WHERE input_id = %s",
            (pending.input_id.value,),
        )
        connection.commit()
    assert inputs.open_input(run_id).input_id == failed.input_id


def test_fail_all_pending_fails_every_pending_input(stores, run_id) -> None:
    _, inputs, _ = stores
    new = new_input(run_id)
    inputs.create_pending(new)

    count = inputs.fail_all_pending(
        PlayerInputFailure("interrupted", "Durch Neustart des Backends abgebrochen")
    )

    assert count >= 1
    failed = inputs.get(run_id, new.input_id)
    assert failed.status is PlayerInputStatus.FAILED
    assert failed.failure.kind == "interrupted"
    assert inputs.fail_all_pending(PlayerInputFailure("interrupted", "x")) == 0


def completed_request(run_id: StableId, input_id: StableId, turn_id: StableId):
    turn = StoryTurn(
        turn_id,
        StorySequence(1),
        "Ich gehe.",
        "Du gehst.",
        StateRevision(1),
        StateRevision(2),
        datetime(2026, 8, 6, 10, tzinfo=UTC),
        input_id,
    )
    changes = ApprovedChangeSet(sid(f"p-{uuid4()}"), StateRevision(1))
    return CompletedTurnPersistenceRequest(run_id, changes, turn, None, input_id)


def test_committing_a_turn_sets_its_input_done_with_the_turn_id(stores, run_id) -> None:
    store, inputs, _ = stores
    new = new_input(run_id)
    inputs.create_pending(new)
    turn_id = sid(f"turn-{uuid4()}")

    store.commit_turn(completed_request(run_id, new.input_id, turn_id))

    done = inputs.get(run_id, new.input_id)
    assert done.status is PlayerInputStatus.DONE
    assert done.turn_id == turn_id
    assert done.failure is None
    assert inputs.open_input(run_id) is None


@pytest.mark.parametrize("state", ["missing", "failed"])
def test_a_commit_without_a_pending_input_changes_nothing(stores, run_id, state) -> None:
    store, inputs, _ = stores
    input_id = sid(f"input-{uuid4()}")
    if state == "failed":
        new = new_input(run_id)
        input_id = new.input_id
        inputs.create_pending(new)
        inputs.mark_failed(run_id, input_id, PlayerInputFailure("model_failure", "x"))

    with pytest.raises(PersistenceConflictError):
        store.commit_turn(completed_request(run_id, input_id, sid(f"turn-{uuid4()}")))

    assert store.load_run(run_id).current_revision == StateRevision(1)
    assert store.load_state(run_id).story.turns == ()


def test_migration_010_turns_existing_turns_into_done_inputs(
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
    old = tmp_path / "old"
    old.mkdir()
    source = Path(PostgresSchemaMigrator(scoped).migration_directory)
    try:
        for path in source.glob("*.sql"):
            # 018, 019, 021, 027, 028, 031 and 032 only add what the store always writes.
            version = int(path.name.split("_", 1)[0])
            if version < 10 or version in (18, 19, 21, 27, 28, 31, 32):
                shutil.copy(path, old / path.name)
        PostgresSchemaMigrator(scoped, old).migrate()

        run_id = sid(f"legacy-{uuid4()}")
        run, state = initial(run_id)
        PostgresGameStore(scoped).create(run, state)
        turn_id = sid(f"turn-{uuid4()}")
        with scoped.connect() as connection:
            connection.execute(
                "INSERT INTO game_state_revisions (run_id, revision, previous_revision)"
                " VALUES (%s, 2, 1)",
                (run_id.value,),
            )
            connection.execute(
                "INSERT INTO story_turns (run_id, turn_id, sequence, player_input,"
                " narration, based_on_revision, resulting_revision, completed_at)"
                " VALUES (%s, %s, 1, 'Ich gehe.', 'Du gehst.', 1, 2, %s)",
                (run_id.value, turn_id.value, datetime(2026, 8, 6, 10, tzinfo=UTC)),
            )
            connection.commit()

        PostgresSchemaMigrator(scoped).migrate()

        migrated = PostgresPlayerInputStore(scoped).get(run_id, turn_id)
        assert migrated.status is PlayerInputStatus.DONE
        assert migrated.turn_id == turn_id
        assert migrated.text == "Ich gehe."
        assert (migrated.issuer, migrated.subject) == (ISSUER, "user-1")
        assert migrated.created_at == datetime(2026, 8, 6, 10, tzinfo=UTC)
        assert PostgresPlayerInputStore(scoped).open_input(run_id) is None
    finally:
        with connections.connect() as connection:
            connection.execute(f"DROP SCHEMA {schema} CASCADE")
            connection.commit()



def test_archive_failed_archives_only_the_failed_inputs_of_that_run(
    stores, run_id
) -> None:
    store, inputs, _ = stores
    failed = new_input(run_id, "Fehlgeschlagen.")
    inputs.create_pending(failed)
    inputs.mark_failed(
        run_id, failed.input_id, PlayerInputFailure("model_timeout", "Zeit", 60.0)
    )
    other_id = sid(f"inputs-{uuid4()}")
    other_run, other_state = initial(other_id)
    store.create(other_run, other_state)
    try:
        other = new_input(other_id, "Andere.")
        inputs.create_pending(other)
        inputs.mark_failed(other_id, other.input_id, PlayerInputFailure("x", "y"))

        archived = inputs.archive_failed(run_id)

        assert archived == 1
        after = inputs.get(run_id, failed.input_id)
        assert after.status is PlayerInputStatus.ARCHIVED
        assert after.failure is None
        assert after.archived_at is not None
        assert inputs.open_input(run_id) is None
        assert inputs.get(other_id, other.input_id).status is PlayerInputStatus.FAILED
        assert inputs.archive_failed(run_id) == 0
    finally:
        _delete_run(stores[2], other_id)


def test_archive_failed_leaves_pending_and_done_inputs_alone(stores, run_id) -> None:
    store, inputs, _ = stores
    done = new_input(run_id, "Fertig.")
    inputs.create_pending(done)
    store.commit_turn(completed_request(run_id, done.input_id, sid(f"turn-{uuid4()}")))
    pending = new_input(run_id, "Läuft.")
    inputs.create_pending(pending)

    assert inputs.archive_failed(run_id) == 0

    assert inputs.get(run_id, done.input_id).status is PlayerInputStatus.DONE
    assert inputs.get(run_id, pending.input_id).status is PlayerInputStatus.PENDING


def test_a_loaded_turn_knows_the_input_it_answers(stores, run_id) -> None:
    store, inputs, _ = stores
    new = new_input(run_id)
    inputs.create_pending(new)
    turn_id = sid(f"turn-{uuid4()}")

    store.commit_turn(completed_request(run_id, new.input_id, turn_id))

    (turn,) = store.load_state(run_id).story.turns
    assert turn.id == turn_id
    assert turn.input_id == new.input_id


def _failed(inputs, run_id, text="Fehlgeschlagen"):
    input_id = sid(f"input-{uuid4()}")
    inputs.create_pending(NewPlayerInput(input_id, run_id, ISSUER, "u", text))
    inputs.mark_failed(run_id, input_id, PlayerInputFailure("model_timeout", "zu lang", 30.0))
    return input_id


def test_a_failed_input_can_be_reopened_as_pending(stores, run_id) -> None:
    _, inputs, _ = stores
    input_id = _failed(inputs, run_id)

    reopened = inputs.reopen_failed(run_id, input_id)

    assert reopened.input_id == input_id
    assert reopened.status is PlayerInputStatus.PENDING
    assert reopened.failure is None and reopened.archived_at is None
    assert inputs.open_input(run_id) == reopened


def test_only_a_failed_input_can_be_reopened(stores, run_id) -> None:
    _, inputs, _ = stores
    pending = sid(f"input-{uuid4()}")
    inputs.create_pending(NewPlayerInput(pending, run_id, ISSUER, "u", "Läuft"))

    with pytest.raises(PersistenceConflictError):
        inputs.reopen_failed(run_id, pending)
    with pytest.raises(PersistenceNotFoundError):
        inputs.reopen_failed(run_id, sid("missing"))


def test_reopening_a_failed_input_while_another_is_pending_is_a_conflict(stores, run_id) -> None:
    _, inputs, _ = stores
    failed = _failed(inputs, run_id)
    inputs.create_pending(NewPlayerInput(sid(f"input-{uuid4()}"), run_id, ISSUER, "u", "Neu"))

    with pytest.raises(PersistenceConflictError):
        inputs.reopen_failed(run_id, failed)

    assert inputs.get(run_id, failed).status is PlayerInputStatus.FAILED


def test_a_failed_input_is_replaced_by_a_new_pending_one_in_one_step(stores, run_id) -> None:
    _, inputs, _ = stores
    failed = _failed(inputs, run_id)
    new_id = sid(f"input-{uuid4()}")

    created = inputs.replace_failed(
        run_id, failed, NewPlayerInput(new_id, run_id, ISSUER, "u", "Anders")
    )

    assert created.input_id == new_id and created.status is PlayerInputStatus.PENDING
    old = inputs.get(run_id, failed)
    assert old.status is PlayerInputStatus.ARCHIVED and old.failure is None
    assert inputs.open_input(run_id) == created


def test_a_failing_replacement_leaves_the_failed_input_failed(stores, run_id) -> None:
    _, inputs, _ = stores
    failed = _failed(inputs, run_id)

    with pytest.raises(PersistenceConflictError):  # the id of the new input exists already
        inputs.replace_failed(run_id, failed, NewPlayerInput(failed, run_id, ISSUER, "u", "X"))

    assert inputs.get(run_id, failed).status is PlayerInputStatus.FAILED


def test_an_input_without_text_is_stored_committed_and_read_back_as_none(
    stores, run_id
) -> None:
    store, inputs, connections = stores
    new = new_input(run_id, None)

    created = inputs.create_pending(new)
    request = completed_request(run_id, new.input_id, sid(f"turn-{uuid4()}"))
    store.commit_turn(replace(request, turn=replace(request.turn, player_input=None)))

    assert created.text is None
    assert inputs.get(run_id, new.input_id).text is None
    assert store.load_state(run_id).story.turns[0].player_input is None
    with connections.connect() as connection:
        row = connection.execute(
            "SELECT i.text, t.player_input FROM player_inputs i"
            " JOIN story_turns t ON t.turn_id = i.turn_id WHERE i.input_id = %s",
            (new.input_id.value,),
        ).fetchone()
    assert (row["text"], row["player_input"]) == (None, None)


@pytest.mark.parametrize("table", ["player_inputs", "story_turns"])
def test_the_database_still_rejects_an_empty_text(stores, run_id, table) -> None:
    store, inputs, connections = stores
    new = new_input(run_id)
    inputs.create_pending(new)
    store.commit_turn(completed_request(run_id, new.input_id, sid(f"turn-{uuid4()}")))
    column = "text" if table == "player_inputs" else "player_input"

    with pytest.raises(psycopg.errors.CheckViolation):
        with connections.connect() as connection:
            connection.execute(
                f"UPDATE {table} SET {column} = '' WHERE run_id = %s", (run_id.value,)
            )


def test_a_failed_input_without_text_is_replaced_and_reopened(stores, run_id) -> None:
    _, inputs, _ = stores
    first = new_input(run_id, None)
    inputs.create_pending(first)
    inputs.mark_failed(run_id, first.input_id, PlayerInputFailure("model_failure", "x"))

    reopened = inputs.reopen_failed(run_id, first.input_id)
    inputs.mark_failed(run_id, first.input_id, PlayerInputFailure("model_failure", "x"))
    replaced = inputs.replace_failed(run_id, first.input_id, new_input(run_id, None))

    assert (reopened.text, replaced.text) == (None, None)


def test_migration_022_keeps_existing_turns_and_allows_turns_without_input(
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
    old = tmp_path / "old"
    old.mkdir()
    migrator = PostgresSchemaMigrator(scoped)
    try:
        for path in Path(migrator.migration_directory).glob("*.sql"):
            # 027, 028, 031 and 032 only add what the store always writes.
            version = int(path.name.split("_", 1)[0])
            if version < 22 or version in (27, 28, 31, 32):
                shutil.copy(path, old / path.name)
        PostgresSchemaMigrator(scoped, old).migrate()

        run_id = sid(f"legacy-{uuid4()}")
        run, state = initial(run_id)
        store = PostgresGameStore(scoped)
        store.create(run, state)
        inputs = PostgresPlayerInputStore(scoped)
        new = new_input(run_id, "Ich warte.")
        inputs.create_pending(new)
        store.commit_turn(completed_request(run_id, new.input_id, sid(f"t-{uuid4()}")))

        with pytest.raises(PersistenceError):
            inputs.create_pending(new_input(run_id, None))

        migrator.migrate()

        assert inputs.get(run_id, new.input_id).text == "Ich warte."
        assert store.load_state(run_id).story.turns[0].player_input == "Ich gehe."
        assert inputs.create_pending(new_input(run_id, None)).text is None
    finally:
        with connections.connect() as connection:
            connection.execute(f"DROP SCHEMA {schema} CASCADE")
            connection.commit()
