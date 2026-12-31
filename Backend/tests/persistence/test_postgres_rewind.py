from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from uuid import uuid4

import psycopg.errors
import pytest

from story_game.application.game_models import (
    CompletedTurnPersistenceRequest,
    ConfigurationPersistenceRequest,
    RewindPersistenceRequest,
    StateChangePersistenceRequest,
)
from story_game.application.player_input import (
    NewPlayerInput,
    PlayerInputFailure,
    PlayerInputStatus,
)
from story_game.application.image_catalog import PromptStyle
from story_game.application.scene_image import (
    NewSceneImage,
    ImageGenerationPlan,
    SceneImageContent,
)
from story_game.domain import (
    UpdateGoal,
    GoalStatus,
    GoalStageEntry,
    GoalStage,
    AddFact,
    AddGoal,
    ApprovedChangeSet,
    CharacterProfile,
    Goal,
    GoalKind,
    EditCharacter,
    Fact,
    StableId,
    StateRevision,
    StorySequence,
    StorySummarySegment,
    StoryTurn,
)
from story_game.infrastructure.persistence.errors import (
    PersistenceConflictError,
    PersistenceNotFoundError,
)
from story_game.infrastructure.persistence.postgres import (
    PostgresPlayerInputStore,
    PostgresSceneImageStore,
)
from story_game.application.ports import GameStateTurnInProgressError
from tests.ids import sid
from tests.persistence.test_postgres_persistence import (  # noqa: F401
    _delete_run,
    configuration,
    initial,
    postgres_store,
)

ISSUER = "https://identity.example/realms/story"
SUBJECT = "user-1"


class Run:
    """A run with three played turns: revisions 1..4, turn n resulting in n + 1."""

    def __init__(self, store, connections) -> None:
        self.store = store
        self.connections = connections
        self.inputs = PostgresPlayerInputStore(connections)
        self.images = PostgresSceneImageStore(connections)
        self.run_id = sid(f"rewind-{uuid4()}")
        self.input_ids: dict[int, StableId] = {}
        self.turn_ids: dict[int, StableId] = {}
        run, state = initial(self.run_id)
        store.create(run, state)

    def play(
        self,
        sequence: int,
        *,
        summary: tuple[int, int] | None = None,
        options: tuple[str, ...] = (),
    ) -> None:
        revision = self.store.load_run(self.run_id).current_revision
        input_id = sid(f"input-{uuid4()}")
        turn_id = sid(f"turn-{uuid4()}")
        self.inputs.create_pending(
            NewPlayerInput(input_id, self.run_id, ISSUER, SUBJECT, f"Eingabe {sequence}")
        )
        turn = StoryTurn(
            turn_id,
            StorySequence(sequence),
            f"Eingabe {sequence}",
            f"Erzählung {sequence}",
            revision,
            revision.next(),
            datetime(2026, 8, 6, 10, sequence, tzinfo=UTC),
            input_id,
        )
        segment = (
            None
            if summary is None
            else StorySummarySegment(
                StorySequence(summary[0]),
                StorySequence(summary[1]),
                f"Zusammenfassung {summary[0]}-{summary[1]}",
                revision.next(),
            )
        )
        changes = ApprovedChangeSet(
            sid(f"p-{uuid4()}"),
            revision,
            (AddFact(Fact(sid(f"fact-{sequence}"), f"Fakt {sequence}")),),
        )
        self.store.commit_turn(
            CompletedTurnPersistenceRequest(
                self.run_id, changes, turn, segment, input_id, continuation_options=options
            )
        )
        self.input_ids[sequence] = input_id
        self.turn_ids[sequence] = turn_id

    def add_image(self, turn_sequence: int):
        options = ImageGenerationPlan(
            model="m", prompt_style=PromptStyle.SENTENCES, loras=(), negative_prompt=None,
            refine=None, width=64, height=64, seed=1,
        )
        image = NewSceneImage(
            sid(f"img-{uuid4()}"), self.run_id, turn_sequence, options,
            datetime(2026, 10, 4, 12, tzinfo=UTC),
        )
        self.images.create_pending(image)
        return image.image_id

    def rewind_request(self, sequence: int, base: int | None = None):
        current = self.store.load_run(self.run_id).current_revision
        return RewindPersistenceRequest(
            self.run_id,
            current if base is None else StateRevision(base),
            self.input_ids[sequence],
        )

    def count(self, sql: str) -> int:
        with self.connections.connect() as connection:
            return connection.execute(sql, (self.run_id.value,)).fetchone()["n"]


@pytest.fixture
def played(postgres_store):  # noqa: F811
    store, connections = postgres_store
    run = Run(store, connections)
    run.play(1, summary=(1, 1))
    run.play(2)
    run.play(3, summary=(2, 3))
    yield run
    _delete_run(connections, run.run_id)


def test_rewinding_writes_a_copy_of_the_state_before_the_input(played: Run) -> None:
    store = played.store

    state = store.rewind(played.rewind_request(2))

    assert state.revision == StateRevision(5)
    assert store.load_run(played.run_id).current_revision == StateRevision(5)
    assert store.load_state(played.run_id) == state
    assert [fact.statement for fact in state.world.facts] == [
        "Der Dungeon ist geöffnet.",
        "Fakt 1",
    ]
    assert [turn.sequence.value for turn in state.story.turns] == [1]
    assert [s.text for s in state.story.summaries] == ["Zusammenfassung 1-1"]
    assert state.story.current_turn_sequence == 1
    # Nothing was deleted: the earlier revisions stay readable and consecutive.
    assert played.count("SELECT count(*) AS n FROM game_state_revisions WHERE run_id = %s") == 5
    assert store.load_state(played.run_id, revision=StateRevision(2)).revision.value == 2


def _edit(run: Run, base: int, **profile: str) -> StateChangePersistenceRequest:
    edit = EditCharacter(
        sid("almas"), "Neu.", CharacterProfile(**profile), "Almas Rhun", ("Almas",)
    )
    changes = ApprovedChangeSet(sid(f"p-{uuid4()}"), StateRevision(base), (edit,))
    return StateChangePersistenceRequest(run.run_id, changes)


def test_a_user_edit_is_a_revision_without_a_turn_and_survives_a_rewind(
    played: Run,
) -> None:
    store = played.store

    edited = store.commit_changes(_edit(played, 4, age="50"))

    assert edited.revision == StateRevision(5)
    assert store.load_run(played.run_id).current_revision == StateRevision(5)
    assert store.load_state(played.run_id) == edited
    assert len(edited.story.turns) == 3
    rewound = store.rewind(played.rewind_request(2))
    assert store.load_state(played.run_id) == rewound
    almas = rewound.world.entity(sid("almas"))
    assert (almas.description, almas.profile.age) == ("Neu.", "50")
    assert (almas.label, almas.aliases) == ("Almas Rhun", ("Almas",))
    assert almas.profile.name_settled
    assert len(rewound.story.turns) == 1


def test_a_user_edit_needs_the_current_revision_and_no_running_turn(played: Run) -> None:
    with pytest.raises(PersistenceConflictError):
        played.store.commit_changes(_edit(played, 3))
    played.inputs.create_pending(
        NewPlayerInput(sid(f"input-{uuid4()}"), played.run_id, ISSUER, SUBJECT, "Weiter")
    )
    with pytest.raises(GameStateTurnInProgressError):
        played.store.commit_changes(_edit(played, 4))
    assert played.store.load_run(played.run_id).current_revision == StateRevision(4)


def test_rewinding_keeps_the_quest_switch_and_takes_the_goals_of_the_target(
    played: Run,
) -> None:
    store = played.store
    quest = Goal(sid("quest"), GoalKind.MAIN, "Titel", "Beschreibung")
    added = store.commit_changes(
        StateChangePersistenceRequest(
            played.run_id,
            ApprovedChangeSet(sid(f"p-{uuid4()}"), StateRevision(4), (AddGoal(quest),)),
        )
    )
    store.update_configuration(
        ConfigurationPersistenceRequest(
            played.run_id,
            added.revision,
            replace(added.configuration, quests_enabled=False),
        )
    )

    rewound = store.rewind(played.rewind_request(3))

    assert rewound.configuration.quests_enabled is False
    assert rewound.world.goals == ()
    assert store.load_state(played.run_id) == rewound


def test_rewinding_takes_the_counted_entries_of_the_target(played: Run) -> None:
    store = played.store
    stage = GoalStage("Aufträge", 2, (GoalStageEntry("Zaun", StorySequence(1)),))
    quest = Goal(
        sid("quest"), GoalKind.MAIN, "Titel", "Beschreibung", stages=(stage,)
    )
    store.commit_changes(
        StateChangePersistenceRequest(
            played.run_id,
            ApprovedChangeSet(sid(f"p-{uuid4()}"), StateRevision(4), (AddGoal(quest),)),
        )
    )
    played.play(4)
    current = store.load_state(played.run_id)
    fuller = replace(
        stage, entries=(*stage.entries, GoalStageEntry("Dach", StorySequence(4)))
    )
    store.commit_changes(
        StateChangePersistenceRequest(
            played.run_id,
            ApprovedChangeSet(
                sid(f"p-{uuid4()}"),
                current.revision,
                (UpdateGoal(replace(quest, status=GoalStatus.COMPLETED,
                                    ended_at=StorySequence(4), stages=(fuller,))),),
            ),
        )
    )

    rewound = store.rewind(played.rewind_request(4))

    assert rewound.world.goals == (quest,)


def test_rewinding_archives_later_turns_inputs_segments_and_images(played: Run) -> None:
    kept_image = played.add_image(1)
    later_images = [played.add_image(2), played.add_image(3)]
    failed_id = sid(f"input-{uuid4()}")
    played.inputs.create_pending(NewPlayerInput(failed_id, played.run_id, ISSUER, SUBJECT, "Vierte"))
    played.inputs.mark_failed(played.run_id, failed_id, PlayerInputFailure("model_failure", "x"))

    played.store.rewind(played.rewind_request(2))

    assert played.count("SELECT count(*) AS n FROM story_turns WHERE run_id = %s") == 3
    assert played.count(
        "SELECT count(*) AS n FROM story_turns WHERE run_id = %s AND archived_at IS NOT NULL"
    ) == 2
    assert played.count(
        "SELECT count(*) AS n FROM story_summary_segments WHERE run_id = %s AND archived_at IS NOT NULL"
    ) == 1
    assert played.inputs.get(played.run_id, played.input_ids[1]).status is PlayerInputStatus.DONE
    for sequence in (2, 3):
        archived = played.inputs.get(played.run_id, played.input_ids[sequence])
        assert archived.status is PlayerInputStatus.ARCHIVED
        assert archived.archived_at is not None
        assert archived.turn_id == played.turn_ids[sequence]
    assert played.inputs.get(played.run_id, failed_id).status is PlayerInputStatus.ARCHIVED
    assert played.inputs.open_input(played.run_id) is None
    listed = played.images.list_for_run(played.run_id, 10)
    assert [image.image_id for image in listed] == [kept_image]
    for image_id in later_images:
        assert played.images.get(played.run_id, image_id) is None
    assert played.count("SELECT count(*) AS n FROM scene_images WHERE run_id = %s") == 3


def test_rewinding_clears_the_continuation_options(played: Run) -> None:
    played.play(4, options=("Weiter",))
    assert played.store.load_continuation_options(played.run_id) == ("Weiter",)

    played.store.rewind(played.rewind_request(3))

    assert played.store.load_continuation_options(played.run_id) == ()


def test_a_rewind_that_fails_keeps_the_continuation_options(played: Run) -> None:
    played.play(4, options=("Weiter",))
    request = played.rewind_request(3, base=1)  # stale base revision

    with pytest.raises(PersistenceConflictError):
        played.store.rewind(request)

    assert played.store.load_continuation_options(played.run_id) == ("Weiter",)


def test_rewinding_keeps_the_current_configuration(played: Run) -> None:
    store = played.store
    changed = configuration(tone="grim")
    store.update_configuration(
        ConfigurationPersistenceRequest(played.run_id, StateRevision(4), changed)
    )

    state = store.rewind(played.rewind_request(2))

    assert state.revision == StateRevision(6)
    assert state.configuration == changed


def test_the_story_can_continue_with_the_freed_sequence_numbers(played: Run) -> None:
    played.store.rewind(played.rewind_request(2))
    old_turn_ids = dict(played.turn_ids)

    played.play(2, summary=(2, 2))

    state = played.store.load_state(played.run_id)
    assert state.revision == StateRevision(6)
    assert [turn.sequence.value for turn in state.story.turns] == [1, 2]
    assert state.story.turns[1].id != old_turn_ids[2]
    assert [fact.statement for fact in state.world.facts][-1] == "Fakt 2"
    assert [s.text for s in state.story.summaries] == [
        "Zusammenfassung 1-1",
        "Zusammenfassung 2-2",
    ]


def test_a_pending_input_blocks_the_rewind_and_changes_nothing(played: Run) -> None:
    pending = NewPlayerInput(sid(f"input-{uuid4()}"), played.run_id, ISSUER, SUBJECT, "Läuft")
    played.inputs.create_pending(pending)

    with pytest.raises(GameStateTurnInProgressError):
        played.store.rewind(played.rewind_request(2))

    assert played.store.load_run(played.run_id).current_revision == StateRevision(4)
    assert len(played.store.load_state(played.run_id).story.turns) == 3


def test_a_stale_base_revision_is_a_conflict(played: Run) -> None:
    with pytest.raises(PersistenceConflictError):
        played.store.rewind(played.rewind_request(2, base=3))

    assert played.store.load_run(played.run_id).current_revision == StateRevision(4)


def test_unknown_archived_foreign_and_failed_inputs_are_not_found(
    played: Run, postgres_store  # noqa: F811
) -> None:
    store, connections = postgres_store
    played.store.rewind(played.rewind_request(3))
    archived = played.rewind_request(3)  # input 3 is archived now
    failed_id = sid(f"input-{uuid4()}")
    played.inputs.create_pending(NewPlayerInput(failed_id, played.run_id, ISSUER, SUBJECT, "F"))
    played.inputs.mark_failed(played.run_id, failed_id, PlayerInputFailure("model_failure", "x"))
    other = Run(store, connections)
    other.play(1)
    try:
        requests = [
            RewindPersistenceRequest(played.run_id, StateRevision(5), sid("missing")),
            replace(archived, base_revision=StateRevision(5)),
            RewindPersistenceRequest(played.run_id, StateRevision(5), other.input_ids[1]),
            RewindPersistenceRequest(played.run_id, StateRevision(5), failed_id),
        ]
        for request in requests:
            with pytest.raises(PersistenceNotFoundError):
                store.rewind(request)
        assert store.load_run(played.run_id).current_revision == StateRevision(5)
    finally:
        _delete_run(connections, other.run_id)


def test_a_failure_halfway_rolls_the_whole_rewind_back(played: Run) -> None:
    image_id = played.add_image(3)
    with played.connections.connect() as connection:
        connection.execute(
            "CREATE FUNCTION rewind_test_fail() RETURNS trigger AS $$"
            " BEGIN RAISE EXCEPTION 'rewind test failure'; END $$ LANGUAGE plpgsql"
        )
        connection.execute(
            "CREATE TRIGGER rewind_test_trigger BEFORE UPDATE ON scene_images"
            " FOR EACH ROW EXECUTE FUNCTION rewind_test_fail()"
        )
        connection.commit()
    try:
        with pytest.raises(Exception):
            played.store.rewind(played.rewind_request(2))
    finally:
        with played.connections.connect() as connection:
            connection.execute("DROP TRIGGER rewind_test_trigger ON scene_images")
            connection.execute("DROP FUNCTION rewind_test_fail()")
            connection.commit()

    assert played.store.load_run(played.run_id).current_revision == StateRevision(4)
    assert played.count("SELECT count(*) AS n FROM game_state_revisions WHERE run_id = %s") == 4
    assert played.count(
        "SELECT count(*) AS n FROM story_turns WHERE run_id = %s AND archived_at IS NOT NULL"
    ) == 0
    assert played.inputs.get(played.run_id, played.input_ids[2]).status is PlayerInputStatus.DONE
    assert played.images.get(played.run_id, image_id) is not None


def test_rewinding_can_reopen_the_target_input_as_pending(played: Run) -> None:
    request = replace(played.rewind_request(2), reopen_input=True)

    state = played.store.rewind(request)

    assert state.revision == StateRevision(5)
    reopened = played.inputs.get(played.run_id, played.input_ids[2])
    assert reopened.status is PlayerInputStatus.PENDING
    assert reopened.turn_id is None and reopened.archived_at is None
    assert reopened.failure is None
    assert played.inputs.open_input(played.run_id) == reopened
    # The later input stays archived; only the target is open again.
    assert played.inputs.get(played.run_id, played.input_ids[3]).status is PlayerInputStatus.ARCHIVED
    assert played.inputs.get(played.run_id, played.input_ids[1]).status is PlayerInputStatus.DONE


def test_a_reopened_input_can_be_committed_again_with_the_freed_sequence(played: Run) -> None:
    played.store.rewind(replace(played.rewind_request(2), reopen_input=True))
    reopened = played.inputs.get(played.run_id, played.input_ids[2])
    revision = played.store.load_run(played.run_id).current_revision
    turn = StoryTurn(
        sid(f"turn-{uuid4()}"),
        StorySequence(2),
        reopened.text,
        "Neue Erzählung",
        revision,
        revision.next(),
        datetime(2026, 8, 6, 11, tzinfo=UTC),
        reopened.input_id,
    )
    changes = ApprovedChangeSet(sid(f"p-{uuid4()}"), revision, ())

    played.store.commit_turn(
        CompletedTurnPersistenceRequest(played.run_id, changes, turn, None, reopened.input_id)
    )

    assert played.inputs.get(played.run_id, reopened.input_id).status is PlayerInputStatus.DONE
    assert [t.narration for t in played.store.load_state(played.run_id).story.turns] == [
        "Erzählung 1",
        "Neue Erzählung",
    ]


def test_rewinding_can_replace_the_target_input_by_a_new_pending_one(played: Run) -> None:
    new_id = sid(f"input-{uuid4()}")
    replacement = NewPlayerInput(new_id, played.run_id, ISSUER, SUBJECT, "Geänderte Eingabe")

    state = played.store.rewind(replace(played.rewind_request(2), replacement=replacement))

    assert state.revision == StateRevision(5)
    old = played.inputs.get(played.run_id, played.input_ids[2])
    assert old.status is PlayerInputStatus.ARCHIVED and old.turn_id == played.turn_ids[2]
    created = played.inputs.get(played.run_id, new_id)
    assert created.status is PlayerInputStatus.PENDING
    assert created.text == "Geänderte Eingabe"
    assert played.inputs.open_input(played.run_id) == created


@pytest.mark.parametrize("how", ["reopen", "replace"])
def test_a_failure_after_the_rewind_steps_commits_nothing(played: Run, how: str) -> None:
    """The input is set after the rewind inside the same transaction: when that
    last step fails, the revision, the archived rows and the input stay as before."""
    new_id = sid(f"input-{uuid4()}")
    request = played.rewind_request(2)
    if how == "reopen":
        request = replace(request, reopen_input=True)
    else:
        request = replace(
            request,
            replacement=NewPlayerInput(new_id, played.run_id, ISSUER, SUBJECT, "Neu"),
        )
    with played.connections.connect() as connection:
        connection.execute(
            "CREATE FUNCTION replay_test_fail() RETURNS trigger AS $$"
            " BEGIN RAISE EXCEPTION 'replay test failure'; END $$ LANGUAGE plpgsql"
        )
        connection.execute(
            "CREATE TRIGGER replay_test_trigger BEFORE INSERT OR UPDATE ON player_inputs"
            " FOR EACH ROW WHEN (NEW.status = 'pending')"
            " EXECUTE FUNCTION replay_test_fail()"
        )
        connection.commit()
    try:
        with pytest.raises(Exception):
            played.store.rewind(request)
    finally:
        with played.connections.connect() as connection:
            connection.execute("DROP TRIGGER replay_test_trigger ON player_inputs")
            connection.execute("DROP FUNCTION replay_test_fail()")
            connection.commit()

    assert played.store.load_run(played.run_id).current_revision == StateRevision(4)
    assert played.count("SELECT count(*) AS n FROM game_state_revisions WHERE run_id = %s") == 4
    assert played.count(
        "SELECT count(*) AS n FROM story_turns WHERE run_id = %s AND archived_at IS NOT NULL"
    ) == 0
    assert played.inputs.get(played.run_id, played.input_ids[2]).status is PlayerInputStatus.DONE
    assert played.inputs.open_input(played.run_id) is None
    assert played.count("SELECT count(*) AS n FROM player_inputs WHERE run_id = %s") == 3


def test_a_replacement_input_that_already_exists_is_a_conflict_without_a_rewind(
    played: Run,
) -> None:
    clash = NewPlayerInput(played.input_ids[1], played.run_id, ISSUER, SUBJECT, "Doppelt")

    with pytest.raises(PersistenceConflictError):
        played.store.rewind(replace(played.rewind_request(2), replacement=clash))

    assert played.store.load_run(played.run_id).current_revision == StateRevision(4)
    assert played.inputs.get(played.run_id, played.input_ids[2]).status is PlayerInputStatus.DONE


def test_a_rewind_request_cannot_both_reopen_and_replace(played: Run) -> None:
    replacement = NewPlayerInput(sid("x"), played.run_id, ISSUER, SUBJECT, "Neu")
    with pytest.raises(ValueError):
        replace(played.rewind_request(2), reopen_input=True, replacement=replacement)
    with pytest.raises(ValueError):
        replace(
            played.rewind_request(2),
            replacement=NewPlayerInput(sid("x"), sid("other-run"), ISSUER, SUBJECT, "Neu"),
        )


def _replay_with_real_stores(played: Run):
    from story_game.application.replay_story_input import ReplayStoryInput
    from story_game.application.rewind_story_to_input import RewindStoryToInput
    from story_game.application.run_initiator import RunInitiator

    with played.connections.connect() as connection:
        connection.execute(
            "UPDATE game_runs SET status = 'active' WHERE run_id = %s",
            (played.run_id.value,),
        )
        connection.commit()
    operation = ReplayStoryInput(
        played.store,
        played.inputs,
        RewindStoryToInput(played.store, played.inputs, played.store),
    )
    return operation, RunInitiator(ISSUER, SUBJECT)


def test_replaying_with_real_stores_rewinds_and_reopens_in_one_go(played: Run) -> None:
    from story_game.application import Success
    from story_game.application.replay_story_input import ReplayStoryInputRequest

    replay, initiator = _replay_with_real_stores(played)

    result = replay.apply(
        ReplayStoryInputRequest(played.run_id, initiator, played.input_ids[2], None)
    )

    assert isinstance(result, Success), result
    assert result.data.status is PlayerInputStatus.PENDING
    assert result.data.input_id == played.input_ids[2]
    state = played.store.load_state(played.run_id)
    assert state.revision == StateRevision(5)
    assert [turn.sequence.value for turn in state.story.turns] == [1]
    assert played.inputs.open_input(played.run_id) == result.data


def test_replaying_a_changed_text_with_real_stores_keeps_the_old_input_archived(
    played: Run,
) -> None:
    from story_game.application import Success
    from story_game.application.replay_story_input import ReplayStoryInputRequest

    replay, initiator = _replay_with_real_stores(played)

    result = replay.apply(
        ReplayStoryInputRequest(played.run_id, initiator, played.input_ids[2], " Anders ")
    )

    assert isinstance(result, Success), result
    assert result.data.input_id != played.input_ids[2]
    assert result.data.text == "Anders"
    assert played.inputs.get(played.run_id, played.input_ids[2]).status is PlayerInputStatus.ARCHIVED
    assert played.store.load_run(played.run_id).current_revision == StateRevision(5)


def test_archived_images_are_invisible_to_every_reader(played: Run) -> None:
    image_id = played.add_image(2)
    played.images.complete(
        image_id,
        SceneImageContent(b"png", "image/png"),
        datetime(2026, 10, 4, 12, 1, tzinfo=UTC),
    )
    assert played.images.load_content(played.run_id, image_id) is not None

    played.store.rewind(played.rewind_request(2))

    assert played.images.load_content(played.run_id, image_id) is None
    assert played.images.get(played.run_id, image_id) is None
    assert played.images.find_active(
        played.run_id, 2, created_after=datetime(2000, 1, 1, tzinfo=UTC)
    ) is None


def test_migration_011_keeps_existing_rows_active_and_gives_segments_a_key(
    postgres_store, tmp_path
) -> None:
    import shutil
    from pathlib import Path

    from story_game.infrastructure.persistence.postgres import (
        PostgresConnectionFactory,
        PostgresGameStore,
        PostgresSchemaMigrator,
    )
    from tests.persistence.test_postgres_persistence import POSTGRES_DSN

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
            # 018, 019, 021, 027, 031 and 032 only add what the store always writes.
            version = int(path.name.split("_", 1)[0])
            if version < 11 or version in (18, 19, 21, 27, 31, 32):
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
            connection.execute(
                "INSERT INTO story_summary_segments (run_id, from_sequence,"
                " through_sequence, text, based_on_revision) VALUES (%s, 1, 1, 'S', 2)",
                (run_id.value,),
            )
            connection.commit()

        PostgresSchemaMigrator(scoped).migrate()

        with scoped.connect() as connection:
            segment = connection.execute(
                "SELECT segment_id, archived_at FROM story_summary_segments"
                " WHERE run_id = %s",
                (run_id.value,),
            ).fetchone()
            assert segment["segment_id"] is not None and segment["archived_at"] is None
            # Uniqueness now holds only among active rows.
            with pytest.raises(psycopg.errors.UniqueViolation):
                connection.execute(
                    "INSERT INTO story_summary_segments (run_id, from_sequence,"
                    " through_sequence, text, based_on_revision) VALUES (%s, 1, 1, 'T', 2)",
                    (run_id.value,),
                )
            connection.rollback()
            connection.execute(
                "UPDATE story_summary_segments SET archived_at = CURRENT_TIMESTAMP"
                " WHERE run_id = %s",
                (run_id.value,),
            )
            connection.execute(
                "INSERT INTO story_summary_segments (run_id, from_sequence,"
                " through_sequence, text, based_on_revision) VALUES (%s, 1, 1, 'T', 2)",
                (run_id.value,),
            )
        with scoped.connect() as connection:
            turn = connection.execute(
                "SELECT archived_at FROM story_turns WHERE run_id = %s", (run_id.value,)
            ).fetchone()
        assert turn["archived_at"] is None
    finally:
        with connections.connect() as connection:
            connection.execute(f"DROP SCHEMA {schema} CASCADE")
            connection.commit()
