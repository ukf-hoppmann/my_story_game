"""Tidying as part of a turn (TASK-096)."""

from __future__ import annotations

from dataclasses import replace

from story_game.application import Failure, Success
from story_game.application.llm import (
    CandidateFact,
    LLMError,
    LLMErrorKind,
    ObsoleteEntry,
    ObsoleteReason,
    TurnChangeCandidate,
    WorldTidyVerdict,
)
from story_game.domain import DeactivateFact
from tests.application import turn_context_world as w
from tests.application.test_play_story_turn import (
    FakeExtractionPort,
    FakeTidyPort,
    request,
    workflow,
)
from tests.application.turn_schedule_double import FixedTurnSchedulePolicy
from tests.application.world_tracking_double import FixedWorldTrackingPolicy

NAMES_A_FACT = Success(WorldTidyVerdict((ObsoleteEntry("f1", ObsoleteReason.DONE),)))


def play(tidy=None, **options):
    port = tidy or FakeTidyPort(NAMES_A_FACT)
    operation, store = workflow(tidy_port=port, **options)
    result = operation.apply(request())
    assert isinstance(result, Success), result
    return port, store


def tidied(store) -> list:
    return [c for c in store.committed.changes.changes if isinstance(c, DeactivateFact)]


def test_a_turn_with_a_due_summary_tidies_up() -> None:
    port, store = play()

    assert len(port.calls) == 1
    first = w.game_state((w.TAVERN,), "x").world.active_facts[0]
    assert [c.fact_id for c in tidied(store)] == [first.id]


def test_without_a_due_summary_nothing_is_asked() -> None:
    port, store = play(summary_interval=10)

    assert port.calls == []
    assert tidied(store) == []


def test_without_world_tracking_nothing_is_asked() -> None:
    port, _ = play(world_tracking=FixedWorldTrackingPolicy(False))

    assert port.calls == []


def test_a_failed_call_keeps_the_turn() -> None:
    broken = FakeTidyPort(Failure(LLMError(LLMErrorKind.TIMEOUT, "zu langsam")))

    port, store = play(broken)

    assert len(port.calls) == 1
    assert tidied(store) == []


def test_the_player_input_never_reaches_the_call() -> None:
    port, _ = play(player_input="GEHEIME EINGABE")

    assert "GEHEIME EINGABE" not in repr(port.calls[0].request)


def test_what_the_extraction_states_again_stays() -> None:
    world = w.game_state((w.TAVERN,), "x").world
    fact = world.active_facts[0]
    again = TurnChangeCandidate(added_facts=(CandidateFact(fact.statement),))
    state = w.game_state((w.TAVERN,), "Maren sitzt am Feuer.")
    state = replace(
        state,
        world=replace(
            state.world, facts=(replace(fact, subject_id=None),), knowledge=()
        ),
    )

    port, store = play(
        extraction_port=FakeExtractionPort(Success(again)), state=state
    )

    assert len(port.calls) == 1
    assert tidied(store) == []


class Order:
    """Which model call ran when."""

    def __init__(self) -> None:
        self.events: list[str] = []

    def port(self, name: str, inner):
        def call(*args):
            self.events.append(name)
            return inner(*args)

        return call


def test_with_one_slot_the_tidying_runs_after_the_other_calls() -> None:
    order = Order()
    extraction, tidy = FakeExtractionPort(), FakeTidyPort(NAMES_A_FACT)
    extraction.extract = order.port("extraction", extraction.extract)
    tidy.find = order.port("tidy", tidy.find)

    play(tidy, extraction_port=extraction, turn_schedule=FixedTurnSchedulePolicy(1, True))

    assert order.events == ["extraction", "tidy"]
