"""„Starten“: the proposed main quest becomes a goal (story-turn rule 9)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from story_game.application import Failure, Success
from story_game.application.game_state import (
    RunAccessDenied,
    RunConflict,
    RunTurnInProgress,
)
from story_game.application.initialization_models import ProposedStage
from story_game.application.main_quest.errors import GoalError, GoalErrorKind
from story_game.application.main_quest.start_main_quest import (
    StartMainQuest,
    StartMainQuestRequest,
)
from story_game.domain import (
    ActorRole,
    GoalKind,
    GoalStage,
    GoalStatus,
    StateRevision,
    StorySequence,
)
from tests.application import turn_context_world as w
from tests.application.goal_store_double import STRANGER, GoalStore, quest
from tests.application.test_play_story_turn import INITIATOR, RUN_ID
from tests.ids import sid

ENDED = quest(GoalStatus.FAILED, ended_at=StorySequence(1))


STAGES = (ProposedStage("Spuren finden", 2), ProposedStage("Ihn stellen"))


def start(store, *, initiator=INITIATOR, base=None, stages=STAGES):
    return StartMainQuest(store, store, store, lambda: sid("g-new")).apply(
        StartMainQuestRequest(
            RUN_ID,
            initiator,
            base or store.state.revision,
            "Den Verräter finden",
            "Wer Bertram bezahlt, ist bekannt.",
            stages,
        )
    )


def test_the_quest_begins_with_the_latest_turn_and_belongs_to_the_players() -> None:
    store = GoalStore(ENDED, turns=3)

    result = start(store)

    assert isinstance(result, Success), result
    assert result.data.revision == StateRevision(2)
    old, new = result.data.world.goals
    assert old == ENDED
    assert (new.id, new.kind, new.status) == (sid("g-new"), GoalKind.MAIN, GoalStatus.OPEN)
    assert (new.title, new.description) == (
        "Den Verräter finden",
        "Wer Bertram bezahlt, ist bekannt.",
    )
    assert (new.started_at, new.ended_at) == (StorySequence(3), None)
    assert new.owner_entity_ids == (w.MAREN, w.ALMA, w.BRUDER)
    assert new.stages == (GoalStage("Spuren finden", 2), GoalStage("Ihn stellen"))
    assert store.commits == 1


@pytest.mark.parametrize(
    "stages",
    [
        (),
        (ProposedStage("a"),) * 4,
        (ProposedStage("  "),),
        (ProposedStage("a", 0),),
        (ProposedStage("a", 6),),
    ],
    ids=["none", "four", "blank", "zero", "six"],
)
def test_impossible_stages_are_refused(stages) -> None:
    _refused(GoalStore(), GoalErrorKind.GOAL_STAGES_INVALID, stages=stages)


def test_before_the_first_turn_it_counts_as_since_the_opening() -> None:
    result = start(GoalStore(turns=0))

    assert isinstance(result, Success), result
    assert result.data.world.goals[0].started_at is None


@pytest.mark.parametrize("players", [("Maren", "Alma"), ()], ids=["two", "none"])
def test_the_owners_are_the_active_player_characters(players) -> None:
    store = GoalStore()
    entities = tuple(
        replace(
            entity,
            actor=replace(
                entity.actor,
                role=ActorRole.PLAYER if entity.label in players else ActorRole.NPC,
            ),
        )
        if entity.actor is not None
        else entity
        for entity in store.state.world.entities
    )
    store.state = replace(
        store.state, world=replace(store.state.world, entities=entities)
    )

    result = start(store)

    assert isinstance(result, Success), result
    labels = {entity.id: entity.label for entity in entities}
    assert tuple(labels[i] for i in result.data.world.goals[0].owner_entity_ids) == players


def _refused(store, expected, **options) -> None:
    result = start(store, **options)

    assert isinstance(result, Failure), result
    if isinstance(expected, GoalErrorKind):
        assert isinstance(result.error, GoalError), result.error
        assert result.error.kind is expected
    else:
        assert isinstance(result.error, expected), result.error
    assert store.commits == 0


def test_each_refusal() -> None:
    _refused(GoalStore(), RunAccessDenied, initiator=STRANGER)
    _refused(GoalStore(), RunConflict, base=StateRevision(9))
    _refused(GoalStore(quests_enabled=False), GoalErrorKind.QUESTS_DISABLED)
    _refused(GoalStore(quest()), GoalErrorKind.MAIN_QUEST_ALREADY_OPEN)
    running = GoalStore()
    running.turn_running = True
    _refused(running, RunTurnInProgress)
