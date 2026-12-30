from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

import pytest

from story_game.application import Failure, Success
from story_game.application.confirm_game_run_proposal import (
    CharacterDecision,
    ConfirmGameRunProposal,
    ConfirmGameRunProposalRequest,
    ItemDecision,
    MainQuestEdit,
)
from story_game.application.initialization_models import ProposedMainQuest, ProposedStage
from story_game.application.game_models import CachedGameRunProposal, LoadedGame
from story_game.application.game_state.errors import RunConflict, RunNotFound, StateRejected
from story_game.application.run_initiator import RunInitiator
from story_game.application.world_approval.derive_fact_visibility import (
    DeriveFactVisibility,
)
from story_game.domain import (
    ActorProfile,
    ActorRole,
    CharacterProfile,
    EntityKind,
    EntityLink,
    Fact,
    GameConfiguration,
    GameRole,
    GameRunStatus,
    Gender,
    Goal,
    GoalStage,
    GoalKind,
    KnowledgeEntry,
    PromptProfile,
    RelationKind,
    StateRevision,
    StorySequence,
    StoryState,
    Visibility,
    WorldEntity,
    WorldState,
)
from tests.ids import sid


FIXED_TIME = datetime(2026, 8, 19, 9, 0, tzinfo=UTC)


def configuration(control_mode: str = "player") -> GameConfiguration:
    return GameConfiguration(
        language="de",
        prompt_profile=PromptProfile(
            genre="dark_fantasy",
            tone="balanced",
            prose_style="balanced",
            perspective="third_person_limited",
            pacing="balanced",
            control_mode=control_mode,
            player_agency="strict",
            consequence="balanced",
            challenge="balanced",
            content_profile="teen",
        ),
        narrative_boundaries=(),
        prompt_package_id="story.base",
        prompt_package_version="1",
    )


class RecordingProposalStore:
    def __init__(self, cached: CachedGameRunProposal | None = None):
        self.cached = cached
        self.deleted: list = []

    def save(self, proposal_id, proposal) -> None:  # pragma: no cover - unused here
        self.cached = proposal

    def load(self, proposal_id):
        return self.cached

    def delete(self, proposal_id) -> None:
        self.deleted.append(proposal_id)
        self.cached = None


class RecordingGameRunCreator:
    def __init__(self):
        self.requests = []
        self.result = None

    def apply(self, request):
        self.requests.append(request)
        if self.result is None:
            self.result = Success(LoadedGame(request.run, request.state))
        return self.result


def initiator() -> RunInitiator:
    return RunInitiator("https://identity.example/story", "user-1")


def maren(role: ActorRole = ActorRole.NEUTRAL) -> WorldEntity:
    return WorldEntity(
        id=sid("maren"), kind=EntityKind.CHARACTER, label="Maren", actor=ActorProfile(role)
    )


def cached_proposal(
    *,
    control_mode: str = "player",
    world: WorldState | None = None,
    suggested_title: str = "Der vorgeschlagene Titel",
    continuation_options: tuple[str, ...] = (),
    main_quest: ProposedMainQuest | None = None,
) -> CachedGameRunProposal:
    return CachedGameRunProposal(
        issuer="https://identity.example/story",
        subject="user-1",
        configuration=configuration(control_mode),
        story_state=StoryState(),
        world_state=world if world is not None else WorldState(entities=(maren(),)),
        suggested_title=suggested_title,
        continuation_options=continuation_options,
        main_quest=main_quest,
    )


def request(
    *,
    run_name: str | None = "Marens Abenteuer",
    character_decisions: tuple[CharacterDecision, ...] = (),
    item_decisions: tuple[ItemDecision, ...] = (),
    main_quest: MainQuestEdit | None = None,
) -> ConfirmGameRunProposalRequest:
    return ConfirmGameRunProposalRequest(
        proposal_id=sid("proposal"),
        run_name=run_name,
        initiator=initiator(),
        character_decisions=character_decisions,
        item_decisions=item_decisions,
        main_quest=main_quest,
    )


def test_the_opening_continuation_options_are_persisted_with_the_run() -> None:
    store = RecordingProposalStore(cached_proposal(continuation_options=("Weiter", "Rasten")))
    creator = RecordingGameRunCreator()
    operation = ConfirmGameRunProposal(
        store, creator, DeriveFactVisibility(), new_id=lambda: sid("run"), now=lambda: FIXED_TIME
    )

    result = operation.apply(
        request(character_decisions=(CharacterDecision(sid("maren"), "player"),))
    )

    assert isinstance(result, Success)
    assert creator.requests[0].continuation_options == ("Weiter", "Rasten")


def test_confirms_a_player_role_and_persists_the_run() -> None:
    store = RecordingProposalStore(cached_proposal())
    creator = RecordingGameRunCreator()
    operation = ConfirmGameRunProposal(
        store, creator, DeriveFactVisibility(), new_id=lambda: sid("run"), now=lambda: FIXED_TIME
    )

    result = operation.apply(
        request(
            character_decisions=(CharacterDecision(sid("maren"), "player"),),
        )
    )

    assert isinstance(result, Success)
    persisted = creator.requests[0]
    assert persisted.run.id == sid("run")
    assert persisted.run.name == "Marens Abenteuer"
    assert persisted.run.status is GameRunStatus.DRAFT
    assert persisted.run.current_revision == StateRevision(1)
    assert persisted.run.members[0].game_role is GameRole.OWNER
    assert persisted.run.members[0].controlled_entity_ids == (sid("maren"),)
    assert persisted.state.world.entities[0].actor.role is ActorRole.PLAYER
    assert store.deleted == [sid("proposal")]


def test_removed_character_and_its_links_and_facts_are_dropped() -> None:
    room = WorldEntity(id=sid("room"), kind=EntityKind.LOCATION, label="Kammer")
    world = WorldState(
        entities=(maren(), room),
        links=(
            EntityLink(
                id=sid("link"),
                source_id=sid("maren"),
                target_id=sid("room"),
                kind=RelationKind.LOCATED_IN,
            ),
        ),
        facts=(Fact(id=sid("fact"), statement="Maren ist müde.", subject_id=sid("maren")),),
    )
    store = RecordingProposalStore(cached_proposal(control_mode="director", world=world))
    creator = RecordingGameRunCreator()
    operation = ConfirmGameRunProposal(
        store, creator, DeriveFactVisibility(), new_id=lambda: sid("run"), now=lambda: FIXED_TIME
    )

    result = operation.apply(
        request(character_decisions=(CharacterDecision(sid("maren"), "npc", removed=True),))
    )

    assert isinstance(result, Success)
    world_state = creator.requests[0].state.world
    assert [entity.id for entity in world_state.entities] == [sid("room")]
    assert world_state.links == ()
    assert world_state.facts == ()


def test_removed_item_and_its_links_are_dropped() -> None:
    sword = WorldEntity(id=sid("sword"), kind=EntityKind.ITEM, label="Schwert")
    world = WorldState(
        entities=(maren(ActorRole.PLAYER), sword),
        links=(
            EntityLink(
                id=sid("link"),
                source_id=sid("maren"),
                target_id=sid("sword"),
                kind=RelationKind.POSSESSES,
            ),
        ),
    )
    store = RecordingProposalStore(cached_proposal(world=world))
    creator = RecordingGameRunCreator()
    operation = ConfirmGameRunProposal(
        store, creator, DeriveFactVisibility(), new_id=lambda: sid("run"), now=lambda: FIXED_TIME
    )

    result = operation.apply(
        request(
            character_decisions=(CharacterDecision(sid("maren"), "player"),),
            item_decisions=(ItemDecision(sid("sword"), removed=True),),
        )
    )

    assert isinstance(result, Success)
    world_state = creator.requests[0].state.world
    assert [entity.id for entity in world_state.entities] == [sid("maren")]
    assert world_state.links == ()


def test_confirming_writes_the_run_name_only_to_the_content_channel() -> None:
    from tests.application.diagnostics_double import FakeDiagnosticsLog

    diagnostics = FakeDiagnosticsLog()
    store = RecordingProposalStore(cached_proposal())
    operation = ConfirmGameRunProposal(
        store,
        RecordingGameRunCreator(),
        DeriveFactVisibility(),
        new_id=lambda: sid("run"),
        now=lambda: FIXED_TIME,
        diagnostics=diagnostics,
    )

    operation.apply(
        request(character_decisions=(CharacterDecision(sid("maren"), "player"),))
    )

    assert [(k, t) for k, _, t in diagnostics.contents] == [
        ("game_run.name", {"run_id": str(sid("run")), "name": "Marens Abenteuer"})
    ]
    assert "Marens Abenteuer" not in repr(diagnostics.traced + diagnostics.recorded)


def test_omitted_run_name_falls_back_to_the_suggested_title() -> None:
    store = RecordingProposalStore(
        cached_proposal(suggested_title="Der alte Dungeon")
    )
    creator = RecordingGameRunCreator()
    operation = ConfirmGameRunProposal(
        store, creator, DeriveFactVisibility(), new_id=lambda: sid("run"), now=lambda: FIXED_TIME
    )

    result = operation.apply(
        request(
            run_name=None,
            character_decisions=(CharacterDecision(sid("maren"), "player"),),
        )
    )

    assert isinstance(result, Success)
    assert creator.requests[0].run.name == "Der alte Dungeon"


def test_blank_run_name_falls_back_to_the_suggested_title() -> None:
    store = RecordingProposalStore(
        cached_proposal(suggested_title="Der alte Dungeon")
    )
    creator = RecordingGameRunCreator()
    operation = ConfirmGameRunProposal(
        store, creator, DeriveFactVisibility(), new_id=lambda: sid("run"), now=lambda: FIXED_TIME
    )

    result = operation.apply(
        request(
            run_name="   ",
            character_decisions=(CharacterDecision(sid("maren"), "player"),),
        )
    )

    assert isinstance(result, Success)
    assert creator.requests[0].run.name == "Der alte Dungeon"


def test_explicit_run_name_wins_over_the_suggested_title() -> None:
    store = RecordingProposalStore(
        cached_proposal(suggested_title="Der alte Dungeon")
    )
    creator = RecordingGameRunCreator()
    operation = ConfirmGameRunProposal(
        store, creator, DeriveFactVisibility(), new_id=lambda: sid("run"), now=lambda: FIXED_TIME
    )

    result = operation.apply(
        request(
            run_name="Marens Abenteuer",
            character_decisions=(CharacterDecision(sid("maren"), "player"),),
        )
    )

    assert isinstance(result, Success)
    assert creator.requests[0].run.name == "Marens Abenteuer"


def test_director_mode_allows_zero_confirmed_player_characters() -> None:
    store = RecordingProposalStore(cached_proposal(control_mode="director"))
    creator = RecordingGameRunCreator()
    operation = ConfirmGameRunProposal(
        store, creator, DeriveFactVisibility(), new_id=lambda: sid("run"), now=lambda: FIXED_TIME
    )

    result = operation.apply(request())

    assert isinstance(result, Success)
    assert creator.requests[0].run.members[0].controlled_entity_ids == ()


def test_player_mode_without_exactly_one_confirmed_player_is_rejected() -> None:
    store = RecordingProposalStore(cached_proposal())
    creator = RecordingGameRunCreator()
    operation = ConfirmGameRunProposal(store, creator, DeriveFactVisibility())

    result = operation.apply(request())

    assert result == Failure(
        StateRejected("Der Player Mode benötigt genau einen bestätigten Spielercharakter")
    )
    assert creator.requests == []


def test_unknown_or_expired_proposal_is_rejected() -> None:
    store = RecordingProposalStore(cached=None)
    creator = RecordingGameRunCreator()
    operation = ConfirmGameRunProposal(store, creator, DeriveFactVisibility())

    result = operation.apply(request())

    assert isinstance(result, Failure)
    assert isinstance(result.error, RunNotFound)


def test_a_proposal_cannot_be_confirmed_by_a_different_initiator() -> None:
    store = RecordingProposalStore(cached_proposal())
    creator = RecordingGameRunCreator()
    operation = ConfirmGameRunProposal(store, creator, DeriveFactVisibility())
    other = ConfirmGameRunProposalRequest(
        proposal_id=sid("proposal"),
        run_name="Fremdes Spiel",
        initiator=RunInitiator("https://identity.example/story", "someone-else"),
        character_decisions=(CharacterDecision(sid("maren"), "player"),),
    )

    result = operation.apply(other)

    assert isinstance(result, Failure)
    assert isinstance(result.error, RunNotFound)
    assert creator.requests == []


def test_propagates_persistence_conflicts_and_keeps_the_proposal_cached() -> None:
    store = RecordingProposalStore(cached_proposal(control_mode="director"))
    creator = RecordingGameRunCreator()
    creator.result = Failure(RunConflict("Die Run-ID existiert bereits."))
    operation = ConfirmGameRunProposal(store, creator, DeriveFactVisibility())

    result = operation.apply(request())

    assert result == Failure(RunConflict("Die Run-ID existiert bereits."))
    assert len(creator.requests) == 1
    assert store.deleted == []


def confirmed_world(world: WorldState, *decisions: CharacterDecision):
    store = RecordingProposalStore(cached_proposal(control_mode="director", world=world))
    creator = RecordingGameRunCreator()
    result = ConfirmGameRunProposal(
        store, creator, DeriveFactVisibility(), new_id=lambda: sid("run"), now=lambda: FIXED_TIME
    ).apply(request(character_decisions=decisions))
    return result, creator


def test_a_role_changes_nothing_else_about_a_character() -> None:
    before = replace(
        maren(), description="Kartografin.", profile=CharacterProfile(age="Mitte 30")
    )

    _, creator = confirmed_world(
        WorldState(entities=(before,)), CharacterDecision(before.id, "player")
    )

    (after,) = creator.requests[0].state.world.entities
    assert after == replace(before, actor=ActorProfile(ActorRole.PLAYER))


def test_the_callers_texts_replace_those_of_the_proposal() -> None:
    before = replace(
        maren(),
        profile=CharacterProfile(age="Mitte 30", gender=Gender.FEMALE, name_settled=True),
    )
    wanted = CharacterProfile(age="Ende 20", traits="stur")

    _, creator = confirmed_world(
        WorldState(entities=(before,)),
        CharacterDecision(
            before.id, "npc", description="  Kartografin.  ", profile=wanted
        ),
    )

    (after,) = creator.requests[0].state.world.entities
    assert after.description == "Kartografin."
    assert after.profile == replace(wanted, name_settled=True)
    assert not after.profile.edited_by_user


def test_only_a_character_can_be_described() -> None:
    lamp = WorldEntity(id=sid("lamp"), kind=EntityKind.ITEM, label="Lampe")

    result, creator = confirmed_world(
        WorldState(entities=(maren(), lamp)),
        CharacterDecision(lamp.id, "npc", description="Leuchtet."),
    )

    assert isinstance(result, Failure)
    assert creator.requests == []


QUEST = ProposedMainQuest("Den Bruder finden", "Maren findet ihren Bruder.")


def _character(name: str) -> WorldEntity:
    return WorldEntity(
        id=sid(name),
        kind=EntityKind.CHARACTER,
        label=name,
        actor=ActorProfile(ActorRole.NEUTRAL),
    )


def _confirm(proposal: CachedGameRunProposal, confirmation: ConfirmGameRunProposalRequest):
    creator = RecordingGameRunCreator()
    ids = iter((sid("run"), sid("goal")))
    result = ConfirmGameRunProposal(
        RecordingProposalStore(proposal),
        creator,
        DeriveFactVisibility(),
        new_id=lambda: next(ids),
        now=lambda: FIXED_TIME,
    ).apply(confirmation)
    return result, creator


@pytest.mark.parametrize(
    ("control_mode", "players"),
    [
        ("player", ("maren",)),
        ("director", ("maren", "alma")),
        ("director", ()),
    ],
)
def test_the_main_quest_belongs_to_the_confirmed_player_characters(
    control_mode: str, players: tuple[str, ...]
) -> None:
    world = WorldState(entities=(_character("maren"), _character("alma")))

    result, creator = _confirm(
        cached_proposal(control_mode=control_mode, world=world, main_quest=QUEST),
        request(
            character_decisions=tuple(
                CharacterDecision(sid(name), "player") for name in players
            )
        ),
    )

    assert isinstance(result, Success)
    (goal,) = creator.requests[0].state.world.goals
    assert goal == Goal(
        goal.id,
        GoalKind.MAIN,
        QUEST.title,
        QUEST.description,
        owner_entity_ids=tuple(sid(name) for name in players),
    )


@pytest.mark.parametrize(
    ("edit", "expected"),
    [
        (MainQuestEdit(title="Neuer Titel"), ("Neuer Titel", QUEST.description)),
        (MainQuestEdit(description="Neu."), (QUEST.title, "Neu.")),
        (MainQuestEdit(), (QUEST.title, QUEST.description)),
    ],
)
def test_the_caller_can_change_the_texts_of_the_main_quest(
    edit: MainQuestEdit, expected: tuple[str, str]
) -> None:
    result, creator = _confirm(
        cached_proposal(control_mode="director", main_quest=QUEST),
        request(main_quest=edit),
    )

    assert isinstance(result, Success)
    (goal,) = creator.requests[0].state.world.goals
    assert (goal.title, goal.description) == expected


@pytest.mark.parametrize(
    ("proposed", "edit"),
    [
        (QUEST, MainQuestEdit(title="  ")),
        (QUEST, MainQuestEdit(description="")),
        (None, MainQuestEdit(title="Eigenes Ziel", description="Eigene Beschreibung")),
    ],
)
def test_an_invalid_change_of_the_main_quest_is_rejected(
    proposed: ProposedMainQuest | None, edit: MainQuestEdit
) -> None:
    result, creator = _confirm(
        cached_proposal(control_mode="director", main_quest=proposed),
        request(main_quest=edit),
    )

    assert isinstance(result, Failure)
    assert isinstance(result.error, StateRejected)
    assert creator.requests == []


def test_a_proposal_without_main_quest_gives_no_goal() -> None:
    result, creator = _confirm(cached_proposal(control_mode="director"), request())

    assert isinstance(result, Success)
    assert creator.requests[0].state.world.goals == ()


STAGED = ProposedMainQuest(
    "Vertrauen gewinnen",
    "Der Müller vertraut Maren.",
    (ProposedStage("Kleine Aufträge", 3), ProposedStage("Großer Auftrag", 1)),
)


def _confirmed_stages(edit: MainQuestEdit | None):
    result, creator = _confirm(
        cached_proposal(control_mode="director", main_quest=STAGED),
        request(main_quest=edit),
    )
    assert isinstance(result, Success), result
    (goal,) = creator.requests[0].state.world.goals
    return goal.stages


def test_the_goal_gets_the_proposed_stages_uncounted() -> None:
    assert _confirmed_stages(None) == (
        GoalStage("Kleine Aufträge", 3),
        GoalStage("Großer Auftrag", 1),
    )


def test_a_complete_list_replaces_the_proposed_stages() -> None:
    edit = MainQuestEdit(stages=(ProposedStage(" Siegel ", 2),))

    assert _confirmed_stages(edit) == (GoalStage("Siegel", 2),)


@pytest.mark.parametrize(
    "stages",
    [
        (),
        tuple(ProposedStage(f"E{n}", 1) for n in range(4)),
        (ProposedStage("  ", 1),),
        (ProposedStage("Siegel", 0),),
        (ProposedStage("Siegel", 6),),
    ],
)
def test_an_invalid_list_of_stages_is_rejected(stages) -> None:
    result, creator = _confirm(
        cached_proposal(control_mode="director", main_quest=STAGED),
        request(main_quest=MainQuestEdit(stages=stages)),
    )

    assert isinstance(result, Failure)
    assert isinstance(result.error, StateRejected)
    assert creator.requests == []


def _secret_world() -> WorldState:
    """Maren and Jonas; one secret Jonas knows first, one public fact about Lio."""
    jonas, lio = (
        WorldEntity(
            id=sid(name), kind=EntityKind.CHARACTER, label=name.title(),
            actor=ActorProfile(ActorRole.NEUTRAL),
        )
        for name in ("jonas", "lio")
    )
    return WorldState(
        entities=(maren(), jonas, lio),
        facts=(
            Fact(sid("secret"), "Der Schatz liegt im Brunnen.",
                 visibility=Visibility.actor_known(sid("jonas"))),
            Fact(sid("open"), "Lio ist groß.", subject_id=sid("lio")),
        ),
        knowledge=tuple(
            KnowledgeEntry(sid(actor), sid(fact), StorySequence(1))
            for actor, fact in (
                ("jonas", "secret"), ("maren", "secret"),
                ("maren", "open"), ("lio", "secret"),
            )
        ),
    )


def _confirm_secrets(*decisions: CharacterDecision) -> WorldState:
    creator = RecordingGameRunCreator()
    result = ConfirmGameRunProposal(
        RecordingProposalStore(
            cached_proposal(control_mode="director", world=_secret_world())
        ),
        creator,
        DeriveFactVisibility(),
        new_id=lambda: sid("run"),
        now=lambda: FIXED_TIME,
    ).apply(request(character_decisions=decisions))
    assert isinstance(result, Success)
    return creator.requests[0].state.world


def test_confirmation_keeps_knowledge_and_derives_secrets_with_the_roles() -> None:
    world = _confirm_secrets(CharacterDecision(sid("maren"), "player"))

    assert world.knowledge == _secret_world().knowledge
    assert world.fact(sid("secret")).visibility == Visibility.player_known()
    assert world.fact(sid("open")).visibility == Visibility.public()


def test_without_a_player_a_secret_keeps_the_first_knower() -> None:
    world = _confirm_secrets()

    assert world.fact(sid("secret")).visibility == Visibility.actor_known(sid("jonas"))


def test_dropping_a_character_drops_its_knowledge_and_that_of_dropped_facts() -> None:
    world = _confirm_secrets(
        CharacterDecision(sid("jonas"), "npc", removed=True),
        CharacterDecision(sid("lio"), "npc", removed=True),
    )

    assert [(e.actor_id, e.fact_id) for e in world.knowledge] == [
        (sid("maren"), sid("secret"))
    ]
    assert world.fact(sid("secret")).visibility == Visibility.actor_known(sid("maren"))


def test_a_secret_nobody_left_knows_is_for_the_director() -> None:
    world = _confirm_secrets(
        *(CharacterDecision(sid(n), "npc", removed=True) for n in ("jonas", "lio", "maren"))
    )

    assert world.knowledge == ()
    assert world.fact(sid("secret")).visibility == Visibility.director_only()
