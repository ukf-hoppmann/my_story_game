from __future__ import annotations

import os
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest

psycopg = pytest.importorskip("psycopg")

from story_game.application.player_input import NewPlayerInput  # noqa: E402
from story_game.application.world_approval.derive_fact_visibility import (  # noqa: E402
    DeriveFactVisibility,
)
from story_game.application.game_models import (  # noqa: E402
    CachedGameRunProposal,
    CompletedTurnPersistenceRequest,
    ConfigurationPersistenceRequest,
    LoadedGame,
    StateChangePersistenceRequest,
)
from story_game.application import (  # noqa: E402
    CharacterDecision,
    ConfirmGameRunProposal,
    ConfirmGameRunProposalRequest,
    Failure,
    RunInitiator,
    Success,
)
from story_game.application.game_state import (  # noqa: E402
    CreateGameRun,
    PromptProfileValidator,
    RunConflict,
)
from story_game.infrastructure.persistence.in_memory_proposal_store import (  # noqa: E402
    InMemoryProposalStore,
)
from story_game.domain import (  # noqa: E402
    ActorProfile,
    ActorRole,
    CharacterProfile,
    AddGoal,
    DomainError,
    EditCharacter,
    ApprovedChangeSet,
    EntityKind,
    Fact,
    InactiveReason,
    FactLifetime,
    GameConfiguration,
    GameRole,
    GameRun,
    GameRunMember,
    GameRunStatus,
    GameState,
    Gender,
    Goal,
    GoalKind,
    GoalStatus,
    PromptProfile,
    StableId,
    StateOperation,
    StateRevision,
    StoryInitialization,
    StorySequence,
    StoryState,
    StorySummarySegment,
    StoryTurn,
    WorldEntity,
    WorldRule,
    WorldState,
)
from story_game.infrastructure.persistence.errors import (  # noqa: E402
    PersistenceConflictError,
    PersistenceConsistencyError,
    PersistenceNotFoundError,
)
from story_game.infrastructure.persistence.postgres import (  # noqa: E402
    PostgresConnectionFactory,
    PostgresGameStore,
    PostgresSchemaMigrator,
)
from story_game.infrastructure.llm import FilePromptPackageCatalog  # noqa: E402
from tests.ids import sid  # noqa: E402


POSTGRES_DSN = os.environ.get("STORY_GAME_POSTGRES_DSN")
PROMPT_ROOT = Path(__file__).resolve().parents[2] / "prompts"


def configuration(
    tone: str | None = "balanced", *, control_mode: str = "player"
) -> GameConfiguration:
    return GameConfiguration(
        language="de",
        prompt_profile=PromptProfile(
            genre="dark_fantasy",
            tone=tone,
            prose_style="balanced",
            perspective="third_person_limited",
            pacing="balanced",
            control_mode=control_mode,
            player_agency="strict",
            consequence="balanced",
            challenge="balanced",
            content_profile="teen",
        ),
        narrative_boundaries=("Keine sexualisierte Gewalt",),
        prompt_package_id="story.base",
        prompt_package_version="1",
    )


def initial(run_id: StableId) -> tuple[GameRun, GameState]:
    timestamp = datetime(2026, 8, 6, tzinfo=UTC)
    almas = WorldEntity(
        sid("almas"),
        EntityKind.CHARACTER,
        "Almas",
        actor=ActorProfile(ActorRole.PLAYER),
    )
    dungeon = WorldEntity(sid("dungeon"), EntityKind.LOCATION, "Dungeonkammer")
    run = GameRun(
        run_id,
        "Almas und das magische Schwert",
        GameRunStatus.DRAFT,
        StateRevision(1),
        (
            GameRunMember(
                "https://identity.example/realms/story",
                "user-1",
                GameRole.OWNER,
                (almas.id,),
            ),
        ),
        timestamp,
        timestamp,
    )
    state = GameState(
        run_id,
        StateRevision(1),
        configuration(),
        WorldState(
            entities=(almas, dungeon),
            facts=(Fact(sid("dungeon-open"), "Der Dungeon ist geöffnet."),),
            rules=(WorldRule(sid("silver"), "Silber verletzt Geister."),),
            scene_location_ids=(dungeon.id,),
        ),
        StoryState(),
    )
    return run, state


@pytest.fixture
def postgres_store() -> tuple[PostgresGameStore, PostgresConnectionFactory]:
    if not POSTGRES_DSN:
        pytest.skip("STORY_GAME_POSTGRES_DSN ist für den PostgreSQL-Test nicht gesetzt")
    connections = PostgresConnectionFactory(POSTGRES_DSN)
    PostgresSchemaMigrator(connections).migrate()
    return PostgresGameStore(connections), connections


def test_postgres_roundtrips_a_complete_initial_game(
    postgres_store: tuple[PostgresGameStore, PostgresConnectionFactory],
) -> None:
    store, connections = postgres_store
    run_id = sid(f"integration-{uuid4()}")
    run, state = initial(run_id)

    try:
        store.create(run, state)

        assert store.load_run(run_id) == run
        assert store.load_state(run_id) == state
        assert store.load_state(run_id, revision=StateRevision(1)) == state
    finally:
        _delete_run(connections, run_id)


def test_postgres_roundtrips_the_opening_initialization(
    postgres_store: tuple[PostgresGameStore, PostgresConnectionFactory],
) -> None:
    store, connections = postgres_store
    run_id = sid(f"integration-{uuid4()}")
    run, state = initial(run_id)
    state = replace(
        state,
        story=StoryState(
            initialization=StoryInitialization(
                prompt="Ein Licht brennt, wo keines brennen sollte.",
                narration="[Test] Eröffnungsprosa.",
                completed_at=datetime(2026, 8, 6, tzinfo=UTC),
            )
        ),
    )

    try:
        store.create(run, state)

        assert store.load_state(run_id).story.initialization == state.story.initialization
    finally:
        _delete_run(connections, run_id)


def test_postgres_roundtrips_an_unset_tone(
    postgres_store: tuple[PostgresGameStore, PostgresConnectionFactory],
) -> None:
    store, connections = postgres_store
    run_id = sid(f"integration-{uuid4()}")
    run, state = initial(run_id)
    state = replace(state, configuration=configuration(tone=None))

    try:
        store.create(run, state)

        loaded = store.load_state(run_id)
        assert loaded.configuration.prompt_profile.tone is None
        with connections.connect() as connection:
            row = connection.execute(
                "SELECT tone FROM game_state_configurations WHERE run_id = %s"
                " AND revision = 1",
                (run_id.value,),
            ).fetchone()
            assert row["tone"] is None
    finally:
        _delete_run(connections, run_id)


def test_confirm_game_run_proposal_persists_revision_one_atomically(
    postgres_store: tuple[PostgresGameStore, PostgresConnectionFactory],
) -> None:
    store, connections = postgres_store
    run_id = sid(f"initial-{uuid4()}")
    proposal_id = sid(f"proposal-{uuid4()}")
    timestamp = datetime(2026, 8, 11, 9, tzinfo=UTC)
    player = WorldEntity(sid("initial-player"), EntityKind.CHARACTER, "Almas")
    proposal_store = InMemoryProposalStore()
    proposal_store.save(
        proposal_id,
        CachedGameRunProposal(
            issuer="https://identity.example/story",
            subject="user-1",
            configuration=configuration(),
            story_state=StoryState(),
            world_state=WorldState(entities=(player,)),
        ),
    )

    operation = ConfirmGameRunProposal(
        proposal_store,
        CreateGameRun(
            store,
            PromptProfileValidator(FilePromptPackageCatalog(PROMPT_ROOT)),
        ),
        DeriveFactVisibility(),
        new_id=lambda: run_id,
        now=lambda: timestamp,
    )

    try:
        result = operation.apply(
            ConfirmGameRunProposalRequest(
                proposal_id=proposal_id,
                run_name="Almas und das magische Schwert",
                initiator=RunInitiator("https://identity.example/story", "user-1"),
                character_decisions=(CharacterDecision(player.id, "player"),),
            )
        )

        assert isinstance(result, Success)
        assert isinstance(result.data, LoadedGame)
        assert result.data.run.status is GameRunStatus.DRAFT
        assert result.data.run.current_revision == StateRevision(1)
        assert result.data.state.revision == StateRevision(1)
        assert store.load_run(run_id) == result.data.run
        assert store.load_state(run_id) == result.data.state
        assert proposal_store.load(proposal_id) is None
    finally:
        _delete_run(connections, run_id)


def test_confirm_game_run_proposal_maps_duplicate_uuid_to_conflict_without_overwrite(
    postgres_store: tuple[PostgresGameStore, PostgresConnectionFactory],
) -> None:
    store, connections = postgres_store
    run_id = sid(f"duplicate-{uuid4()}")
    proposal_id = sid(f"proposal-{uuid4()}")
    timestamp = datetime(2026, 8, 11, 9, tzinfo=UTC)
    creator = CreateGameRun(
        store,
        PromptProfileValidator(FilePromptPackageCatalog(PROMPT_ROOT)),
    )

    def operation(proposal_store: InMemoryProposalStore) -> ConfirmGameRunProposal:
        return ConfirmGameRunProposal(
            proposal_store,
            creator,
            DeriveFactVisibility(),
            new_id=lambda: run_id,
            now=lambda: timestamp,
        )

    def seeded_store() -> InMemoryProposalStore:
        proposal_store = InMemoryProposalStore()
        proposal_store.save(
            proposal_id,
            CachedGameRunProposal(
                issuer="https://identity.example/story",
                subject="user-1",
                configuration=configuration(control_mode="director"),
                story_state=StoryState(),
                world_state=WorldState(),
            ),
        )
        return proposal_store

    request = ConfirmGameRunProposalRequest(
        proposal_id=proposal_id,
        run_name="Leerer Regie-Start",
        initiator=RunInitiator("https://identity.example/story", "user-1"),
    )

    try:
        first = operation(seeded_store()).apply(request)
        # A confirmed proposal is deleted from its cache, so the second
        # attempt needs its own — this test is about the *persistence* layer
        # rejecting a duplicate run id, not about re-confirming one proposal.
        second = operation(seeded_store()).apply(request)

        assert isinstance(first, Success)
        assert second == Failure(
            RunConflict(
                f"Der GameRun existiert bereits oder enthält doppelte Daten: {run_id}"
            )
        )
        assert store.load_run(run_id) == first.data.run
        assert store.load_state(run_id) == first.data.state
    finally:
        _delete_run(connections, run_id)


def test_configuration_revision_does_not_create_a_story_turn(
    postgres_store: tuple[PostgresGameStore, PostgresConnectionFactory],
) -> None:
    store, connections = postgres_store
    run_id = sid(f"integration-{uuid4()}")
    run, state = initial(run_id)

    try:
        store.create(run, state)
        updated = store.update_configuration(
            ConfigurationPersistenceRequest(
                run_id, StateRevision(1), configuration("dark")
            )
        )

        assert updated.revision == StateRevision(2)
        assert updated.configuration.prompt_profile.tone == "dark"
        assert updated.story == StoryState()
        assert store.load_state(run_id, revision=StateRevision(1)) == state
        assert store.load_run(run_id).current_revision == StateRevision(2)
    finally:
        _delete_run(connections, run_id)


def _edit_of(run_id: StableId, entity: str) -> StateChangePersistenceRequest:
    edit = EditCharacter(sid(entity), "Neu.", CharacterProfile())
    return StateChangePersistenceRequest(
        run_id, ApprovedChangeSet(sid(f"edit-{uuid4()}"), StateRevision(1), (edit,))
    )


def test_a_change_on_a_broken_stored_state_is_a_consistency_error(
    postgres_store: tuple[PostgresGameStore, PostgresConnectionFactory],
) -> None:
    store, connections = postgres_store
    run_id = sid(f"integration-{uuid4()}")
    run, state = initial(run_id)

    try:
        store.create(run, state)
        with connections.connect() as connection:
            connection.execute(
                # The scene now points at an entity that is no location.
                "UPDATE world_entities SET kind = 'item' WHERE run_id = %s AND entity_id = %s",
                (run_id.value, sid("dungeon").value),
            )
            connection.commit()

        with pytest.raises(PersistenceConsistencyError):
            store.commit_changes(_edit_of(run_id, "almas"))
    finally:
        _delete_run(connections, run_id)


def test_a_change_the_domain_rejects_stays_a_domain_error(
    postgres_store: tuple[PostgresGameStore, PostgresConnectionFactory],
) -> None:
    store, connections = postgres_store
    run_id = sid(f"integration-{uuid4()}")
    run, state = initial(run_id)

    try:
        store.create(run, state)

        with pytest.raises(DomainError):
            store.commit_changes(_edit_of(run_id, "dungeon"))

        assert store.load_state(run_id) == state
    finally:
        _delete_run(connections, run_id)


def _break_stored_state(connections: PostgresConnectionFactory, run_id: StableId) -> None:
    with connections.connect() as connection:
        connection.execute(
            # The scene now points at an entity that is no location.
            "UPDATE world_entities SET kind = 'item' WHERE run_id = %s AND entity_id = %s",
            (run_id.value, sid("dungeon").value),
        )
        connection.commit()


def _turn_of(
    run_id: StableId, input_id: StableId, *operations: StateOperation
) -> CompletedTurnPersistenceRequest:
    turn = StoryTurn(
        sid("turn-1"),
        StorySequence(1),
        "Weiter.",
        "Die Geschichte geht weiter.",
        StateRevision(1),
        StateRevision(2),
        datetime(2026, 8, 6, 10, tzinfo=UTC),
        input_id=input_id,
    )
    changes = ApprovedChangeSet(sid(f"turn-{uuid4()}"), StateRevision(1), operations)
    return CompletedTurnPersistenceRequest(run_id, changes, turn, None, input_id)


@pytest.mark.parametrize("write", ["update_configuration", "commit_turn"])
def test_writing_on_a_broken_stored_state_is_a_consistency_error(
    postgres_store: tuple[PostgresGameStore, PostgresConnectionFactory], write: str
) -> None:
    store, connections = postgres_store
    run_id = sid(f"integration-{uuid4()}")
    run, state = initial(run_id)

    try:
        store.create(run, state)
        input_id = _store_pending_input(connections, run_id)
        _break_stored_state(connections, run_id)

        with pytest.raises(PersistenceConsistencyError):
            if write == "commit_turn":
                store.commit_turn(_turn_of(run_id, input_id))
            else:
                store.update_configuration(
                    ConfigurationPersistenceRequest(
                        run_id, StateRevision(1), configuration("dark")
                    )
                )
    finally:
        _delete_run(connections, run_id)


def test_a_turn_the_domain_rejects_stays_a_domain_error(
    postgres_store: tuple[PostgresGameStore, PostgresConnectionFactory],
) -> None:
    store, connections = postgres_store
    run_id = sid(f"integration-{uuid4()}")
    run, state = initial(run_id)
    no_character = EditCharacter(sid("dungeon"), "Neu.", CharacterProfile())

    try:
        store.create(run, state)
        input_id = _store_pending_input(connections, run_id)

        with pytest.raises(DomainError):
            store.commit_turn(_turn_of(run_id, input_id, no_character))

        assert store.load_state(run_id) == state
    finally:
        _delete_run(connections, run_id)


def test_completed_turn_and_resulting_state_are_committed_atomically(
    postgres_store: tuple[PostgresGameStore, PostgresConnectionFactory],
) -> None:
    store, connections = postgres_store
    run_id = sid(f"integration-{uuid4()}")
    run, state = initial(run_id)
    goal = Goal(
        sid("find-sword"),
        GoalKind.MAIN,
        "Finde das magische Schwert",
        "Almas muss das Schwert im Dungeon finden.",
        GoalStatus.OPEN,
        (sid("almas"),),
    )
    turn = StoryTurn(
        sid("turn-1"),
        StorySequence(1),
        "Ich gehe in den Dungeon.",
        "Almas betritt den dunklen Dungeon.",
        StateRevision(1),
        StateRevision(2),
        datetime(2026, 8, 6, 10, tzinfo=UTC),
    )
    summary_segment = StorySummarySegment(
        StorySequence(1), StorySequence(1), "Almas hat den Dungeon betreten.", StateRevision(2)
    )

    try:
        store.create(run, state)
        input_id = _store_pending_input(connections, run_id)
        turn = replace(turn, input_id=input_id)
        updated = store.commit_turn(
            CompletedTurnPersistenceRequest(
                run_id,
                ApprovedChangeSet(
                    sid("proposal-1"), StateRevision(1), (AddGoal(goal),)
                ),
                turn,
                summary_segment,
                input_id,
            )
        )

        assert updated.world.goal(goal.id) == goal
        assert updated.story.turns == (turn,)
        assert store.load_state(run_id, revision=StateRevision(1)) == state
        assert store.load_state(run_id, revision=StateRevision(2)) == updated
    finally:
        _delete_run(connections, run_id)


def test_stale_turn_leaves_no_partial_revision_or_turn(
    postgres_store: tuple[PostgresGameStore, PostgresConnectionFactory],
) -> None:
    store, connections = postgres_store
    run_id = sid(f"integration-{uuid4()}")
    run, state = initial(run_id)
    turn = StoryTurn(
        sid("turn-1"),
        StorySequence(1),
        "Weiter.",
        "Die Geschichte geht weiter.",
        StateRevision(1),
        StateRevision(2),
        datetime(2026, 8, 6, 10, tzinfo=UTC),
    )

    try:
        store.create(run, state)
        store.update_configuration(
            ConfigurationPersistenceRequest(run_id, StateRevision(1), configuration())
        )

        with pytest.raises(PersistenceConflictError):
            store.commit_turn(
                CompletedTurnPersistenceRequest(
                    run_id,
                    ApprovedChangeSet(sid("stale"), StateRevision(1)),
                    turn,
                    None,
                    _store_pending_input(connections, run_id),
                )
            )

        assert store.load_run(run_id).current_revision == StateRevision(2)
        with pytest.raises(PersistenceNotFoundError):
            store.load_state(run_id, revision=StateRevision(3))
    finally:
        _delete_run(connections, run_id)


def test_new_baseline_does_not_create_obsolete_story_tables(
    postgres_store: tuple[PostgresGameStore, PostgresConnectionFactory],
) -> None:
    _, connections = postgres_store
    obsolete = (
        "story_events",
        "story_scenes",
        "story_scene_participants",
        "story_chapters",
        "story_threads",
        "story_goals",
        "story_summaries",
    )
    with connections.connect() as connection:
        for table in obsolete:
            assert connection.execute(
                "SELECT to_regclass(%s) AS table_name", (table,)
            ).fetchone()["table_name"] is None


def test_new_baseline_has_no_persisted_evidence_columns(
    postgres_store: tuple[PostgresGameStore, PostgresConnectionFactory],
) -> None:
    _, connections = postgres_store
    with connections.connect() as connection:
        rows = connection.execute(
            """
            SELECT table_name, column_name
            FROM information_schema.columns
            WHERE table_schema = 'public'
              AND table_name IN ('world_facts', 'world_rules')
              AND column_name LIKE 'evidence_%'
            """
        ).fetchall()

    assert rows == []


def test_new_baseline_uses_native_uuid_for_internal_id_columns(
    postgres_store: tuple[PostgresGameStore, PostgresConnectionFactory],
) -> None:
    _, connections = postgres_store
    expected_uuid_columns = {
        ("game_runs", "run_id"),
        ("game_run_members", "run_id"),
        ("game_run_member_controlled_entities", "run_id"),
        ("game_run_member_controlled_entities", "entity_id"),
        ("game_state_revisions", "run_id"),
        ("game_state_configurations", "run_id"),
        ("world_entities", "run_id"),
        ("world_entities", "entity_id"),
        ("world_links", "run_id"),
        ("world_links", "link_id"),
        ("world_links", "source_id"),
        ("world_links", "target_id"),
        ("world_links", "visibility_actor_id"),
        ("world_facts", "run_id"),
        ("world_facts", "fact_id"),
        ("world_facts", "subject_id"),
        ("world_facts", "visibility_actor_id"),
        ("world_knowledge", "run_id"),
        ("world_knowledge", "actor_id"),
        ("world_knowledge", "fact_id"),
        ("world_rules", "run_id"),
        ("world_rules", "rule_id"),
        ("world_rules", "visibility_actor_id"),
        ("world_goals", "run_id"),
        ("world_goals", "goal_id"),
        ("world_goal_owners", "run_id"),
        ("world_goal_owners", "goal_id"),
        ("world_goal_owners", "entity_id"),
        ("world_goal_stages", "run_id"),
        ("world_goal_stages", "goal_id"),
        ("world_goal_stage_entries", "run_id"),
        ("world_goal_stage_entries", "goal_id"),
        ("world_scene_locations", "run_id"),
        ("world_scene_locations", "location_id"),
        ("story_summary_segments", "run_id"),
        ("story_summary_segments", "segment_id"),
        ("scene_images", "run_id"),
        ("scene_images", "image_id"),
        ("story_state_metadata", "run_id"),
        ("story_turns", "run_id"),
        ("story_turns", "turn_id"),
        ("player_inputs", "input_id"),
        ("player_inputs", "run_id"),
        ("player_inputs", "turn_id"),
        ("llm_task_settings", "version_id"),
        ("image_generation_settings", "version_id"),
        ("system_prompts", "version_id"),
    }

    with connections.connect() as connection:
        rows = connection.execute(
            """
            SELECT table_name, column_name
            FROM information_schema.columns
            WHERE table_schema = 'public' AND data_type = 'uuid'
            """
        ).fetchall()

    assert {(row["table_name"], row["column_name"]) for row in rows} == (
        expected_uuid_columns
    )


def test_goal_owners_are_relational_not_json(
    postgres_store: tuple[PostgresGameStore, PostgresConnectionFactory],
) -> None:
    _, connections = postgres_store
    with connections.connect() as connection:
        obsolete_column = connection.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'public'
              AND table_name = 'world_goals'
              AND column_name IN ('related_entity_ids', 'owner_entity_ids')
            """
        ).fetchall()
        tables = connection.execute(
            """
            SELECT to_regclass('world_goal_owners') AS owners,
                   to_regclass('world_goal_related_entities') AS obsolete
            """
        ).fetchone()

    assert obsolete_column == []
    assert (tables["owners"], tables["obsolete"]) == ("world_goal_owners", None)


def test_goals_with_owners_period_and_the_quest_switch_roundtrip(
    postgres_store: tuple[PostgresGameStore, PostgresConnectionFactory],
) -> None:
    store, connections = postgres_store
    run_id = sid(f"integration-{uuid4()}")
    run, state = initial(run_id)
    second = WorldEntity(
        sid("brin"),
        EntityKind.CHARACTER,
        "Brin",
        actor=ActorProfile(ActorRole.PLAYER),
    )
    goals = (
        Goal(
            sid("shared"),
            GoalKind.MAIN,
            "Titel",
            "Beschreibung",
            owner_entity_ids=(second.id, sid("almas")),
        ),
        Goal(
            sid("ended"),
            GoalKind.SIDE,
            "Alt",
            "Vorbei",
            GoalStatus.ABANDONED,
            started_at=StorySequence(2),
            ended_at=StorySequence(4),
        ),
    )
    state = replace(
        state,
        configuration=replace(state.configuration, quests_enabled=False),
        world=replace(
            state.world, entities=(*state.world.entities, second), goals=goals
        ),
    )

    try:
        store.create(run, state)

        assert store.load_state(run_id) == state
    finally:
        _delete_run(connections, run_id)


def test_inactive_facts_and_entities_roundtrip_as_history(
    postgres_store: tuple[PostgresGameStore, PostgresConnectionFactory],
) -> None:
    store, connections = postgres_store
    run_id = sid(f"integration-{uuid4()}")
    run, state = initial(run_id)
    lamp = WorldEntity(
        sid("lamp"), EntityKind.ITEM, "Lampe", inactive_at=StorySequence(4)
    )
    fact = Fact(sid("f-lamp"), "Die Lampe ist zerbrochen.", inactive_at=StorySequence(4))
    world = replace(
        state.world,
        entities=(*state.world.entities, lamp),
        facts=(*state.world.facts, fact),
    )

    try:
        store.create(run, replace(state, world=world))
        loaded = store.load_state(run_id).world

        assert loaded.entity(lamp.id).inactive_at == StorySequence(4)
        assert loaded.fact(fact.id).inactive_at == StorySequence(4)
        assert lamp.id not in {item.id for item in loaded.active_entities}
        assert all(
            item.inactive_at is None
            for item in loaded.entities
            if item.id != lamp.id
        )
    finally:
        _delete_run(connections, run_id)


def test_the_fact_lifetime_roundtrips_and_old_rows_are_permanent(
    postgres_store: tuple[PostgresGameStore, PostgresConnectionFactory],
) -> None:
    store, connections = postgres_store
    run_id = sid(f"integration-{uuid4()}")
    run, state = initial(run_id)
    fact = Fact(sid("f-door"), "Die Tür steht offen.", lifetime=FactLifetime.SCENE)
    world = replace(state.world, facts=(*state.world.facts, fact))

    try:
        store.create(run, replace(state, world=world))
        loaded = store.load_state(run_id).world
        assert loaded.fact(fact.id).lifetime is FactLifetime.SCENE
        assert loaded.fact(sid("dungeon-open")).lifetime is FactLifetime.PERMANENT

        # A row written without the column, as before the migration.
        with connections.connect() as connection:
            connection.execute(
                "INSERT INTO world_facts (run_id, revision, position, fact_id,"
                " statement, visibility_scope)"
                " VALUES (%s, 1, 99, %s, 'Alt.', 'public')",
                (run_id.value, sid("f-old").value),
            )
        old = store.load_state(run_id).world.fact(sid("f-old"))
        assert old.lifetime is FactLifetime.PERMANENT
    finally:
        _delete_run(connections, run_id)


def test_active_since_roundtrips_and_old_rows_have_none(
    postgres_store: tuple[PostgresGameStore, PostgresConnectionFactory],
) -> None:
    store, connections = postgres_store
    run_id = sid(f"integration-{uuid4()}")
    run, state = initial(run_id)
    lamp = WorldEntity(
        sid("lamp"), EntityKind.ITEM, "Lampe", active_since=StorySequence(3)
    )
    cup = WorldEntity(
        sid("cup"),
        EntityKind.ITEM,
        "Becher",
        inactive_at=StorySequence(4),
        inactive_reason=InactiveReason.TIDIED,
    )
    fact = Fact(sid("f-lamp"), "Die Lampe brennt.", active_since=StorySequence(2))
    world = replace(
        state.world,
        entities=(*state.world.entities, lamp, cup),
        facts=(*state.world.facts, fact),
    )

    try:
        store.create(run, replace(state, world=world))
        loaded = store.load_state(run_id).world
        assert loaded == world

        # A row written without the column, as before the migration.
        with connections.connect() as connection:
            connection.execute(
                "INSERT INTO world_facts (run_id, revision, position, fact_id,"
                " statement, visibility_scope)"
                " VALUES (%s, 1, 99, %s, 'Alt.', 'public')",
                (run_id.value, sid("f-old").value),
            )
        assert store.load_state(run_id).world.fact(sid("f-old")).active_since is None
    finally:
        _delete_run(connections, run_id)


def test_the_profile_of_a_character_roundtrips_and_old_rows_are_empty(
    postgres_store: tuple[PostgresGameStore, PostgresConnectionFactory],
) -> None:
    store, connections = postgres_store
    run_id = sid(f"integration-{uuid4()}")
    run, state = initial(run_id)
    profile = CharacterProfile(
        age="Mitte 30",
        gender=Gender.FEMALE,
        appearance="graue Augen",
        background="Botin",
        traits="misstrauisch",
        abilities="liest Karten",
        edited_by_user=True,
    )
    brina = WorldEntity(sid("brina"), EntityKind.CHARACTER, "Brina", profile=profile)
    world = replace(state.world, entities=(*state.world.entities, brina))

    try:
        store.create(run, replace(state, world=world))
        assert store.load_state(run_id).world == world

        # A row written without the column, as before the migration.
        with connections.connect() as connection:
            connection.execute(
                "INSERT INTO world_entities (run_id, revision, position, entity_id,"
                " kind, label, description) VALUES (%s, 1, 99, %s, 'character', 'Alt', '')",
                (run_id.value, sid("old").value),
            )
        old = store.load_state(run_id).world.entity(sid("old"))
        assert old.profile == CharacterProfile()
    finally:
        _delete_run(connections, run_id)


def test_inactive_entries_are_stored_loaded_and_missing_from_the_turn_context(
    postgres_store: tuple[PostgresGameStore, PostgresConnectionFactory],
) -> None:
    """Whole flow: store, load, select the prompt context, map to the API."""
    from story_game.api.mappers.state import game_state_to_api
    from story_game.application import Success
    from story_game.application.story_turn_context import (
        SelectStoryTurnContextRequest,
        build_story_turn_context_selection,
    )
    from story_game.application.story_turn_context_models import SelectionBudget
    from story_game.domain import DeactivateEntity, DeactivateFact

    store, connections = postgres_store
    run_id = sid(f"integration-{uuid4()}")
    run, state = initial(run_id)
    lamp = WorldEntity(sid("lamp"), EntityKind.ITEM, "Lampe")
    world = replace(state.world, entities=(*state.world.entities, lamp))
    world = world.apply_operation(DeactivateEntity(lamp.id, StorySequence(2)))
    world = world.apply_operation(DeactivateFact(sid("dungeon-open"), StorySequence(2)))

    try:
        store.create(run, replace(state, world=world))
        loaded = store.load_state(run_id)

        selected = build_story_turn_context_selection(SelectionBudget()).apply(
            SelectStoryTurnContextRequest(loaded, (sid("almas"),), "Ich nehme die Lampe.")
        )
        assert isinstance(selected, Success)
        assert lamp.id not in {item.id for item in selected.data.entities}
        assert selected.data.facts == ()

        document = game_state_to_api(loaded).world
        assert {item.label: item.inactive_at for item in document.entities}["Lampe"] == 2
        assert document.facts[0].inactive_at == 2
    finally:
        _delete_run(connections, run_id)


def test_scene_locations_are_ordered_and_bound_to_their_revision(
    postgres_store: tuple[PostgresGameStore, PostgresConnectionFactory],
) -> None:
    store, connections = postgres_store
    run_id = sid(f"integration-{uuid4()}")
    run, state = initial(run_id)
    tavern = WorldEntity(sid("tavern"), EntityKind.LOCATION, "Wirtshaus")
    world = replace(
        state.world,
        entities=(*state.world.entities, tavern),
        scene_location_ids=(tavern.id, *state.world.scene_location_ids),
    )

    try:
        store.create(run, replace(state, world=world))
        loaded = store.load_state(run_id)

        assert loaded.world.scene_location_ids == (tavern.id, sid("dungeon"))
        assert loaded.world.primary_scene_location() == tavern.id

        with connections.connect() as connection:
            rows = connection.execute(
                """
                SELECT position, location_id FROM world_scene_locations
                WHERE run_id = %s AND revision = %s
                ORDER BY position
                """,
                (run_id.value, 1),
            ).fetchall()

        assert [row["position"] for row in rows] == [0, 1]
        assert [row["location_id"] for row in rows] == [
            tavern.id.value,
            sid("dungeon").value,
        ]
    finally:
        _delete_run(connections, run_id)


def test_continuation_options_are_stored_with_the_run_and_the_turn(
    postgres_store: tuple[PostgresGameStore, PostgresConnectionFactory],
) -> None:
    store, connections = postgres_store
    run_id = sid(f"integration-{uuid4()}")
    run, state = initial(run_id)
    try:
        store.create(run, state, continuation_options=("Weitergehen", "Umkehren"))
        assert store.load_continuation_options(run_id) == ("Weitergehen", "Umkehren")

        input_id = _store_pending_input(connections, run_id)
        turn = StoryTurn(
            sid("turn-1"),
            StorySequence(1),
            "Ich gehe.",
            "Almas geht.",
            StateRevision(1),
            StateRevision(2),
            datetime(2026, 8, 6, 10, tzinfo=UTC),
            input_id,
        )
        store.commit_turn(
            CompletedTurnPersistenceRequest(
                run_id,
                ApprovedChangeSet(sid("p-1"), StateRevision(1)),
                turn,
                None,
                input_id,
                continuation_options=("Rasten",),
            )
        )

        assert store.load_continuation_options(run_id) == ("Rasten",)
    finally:
        _delete_run(connections, run_id)


def test_a_new_run_without_continuation_options_has_none(
    postgres_store: tuple[PostgresGameStore, PostgresConnectionFactory],
) -> None:
    store, connections = postgres_store
    run_id = sid(f"integration-{uuid4()}")
    run, state = initial(run_id)
    try:
        store.create(run, state)
        assert store.load_continuation_options(run_id) == ()
    finally:
        _delete_run(connections, run_id)


def test_loading_continuation_options_of_an_unknown_run_is_not_found(
    postgres_store: tuple[PostgresGameStore, PostgresConnectionFactory],
) -> None:
    store, _ = postgres_store
    with pytest.raises(PersistenceNotFoundError):
        store.load_continuation_options(sid(f"unknown-{uuid4()}"))


def _store_pending_input(
    connections: PostgresConnectionFactory, run_id: StableId
) -> StableId:
    from story_game.infrastructure.persistence.postgres import PostgresPlayerInputStore

    input_id = sid(f"input-{uuid4()}")
    PostgresPlayerInputStore(connections).create_pending(
        NewPlayerInput(
            input_id, run_id, "https://identity.example/realms/story", "user-1", "Ich gehe."
        )
    )
    return input_id


def _delete_run(connections: PostgresConnectionFactory, run_id: StableId) -> None:
    with connections.connect() as connection:
        with connection.transaction():
            connection.execute(
                "DELETE FROM game_runs WHERE run_id = %s", (run_id.value,)
            )
