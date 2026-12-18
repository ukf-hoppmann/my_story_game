from __future__ import annotations

from story_game.application import Failure, Success
from story_game.application.game_state import RunAccessDenied, RunNotFound
from story_game.application.load_continuation_options import (
    LoadContinuationOptions,
    LoadContinuationOptionsRequest,
)
from story_game.application.ports import GameStateNotFoundError
from tests.application.test_submit_story_turn import INITIATOR, RUN_ID, RunReader, run

STRANGER = ("https://x", "stranger")


class FakeOptions:
    def __init__(self, options: tuple[str, ...] = ()) -> None:
        self.options = options

    def load_continuation_options(self, run_id):
        return self.options


def test_a_member_loads_the_stored_options() -> None:
    operation = LoadContinuationOptions(RunReader(run()), FakeOptions(("Weiter", "Rasten")))

    result = operation.apply(
        LoadContinuationOptionsRequest(RUN_ID, INITIATOR.issuer, INITIATOR.subject)
    )

    assert result == Success(("Weiter", "Rasten"))


def test_a_run_without_options_gives_an_empty_tuple() -> None:
    operation = LoadContinuationOptions(RunReader(run()), FakeOptions())

    result = operation.apply(
        LoadContinuationOptionsRequest(RUN_ID, INITIATOR.issuer, INITIATOR.subject)
    )

    assert result == Success(())


def test_a_non_member_is_denied() -> None:
    operation = LoadContinuationOptions(RunReader(run()), FakeOptions(("Weiter",)))

    result = operation.apply(LoadContinuationOptionsRequest(RUN_ID, *STRANGER))

    assert isinstance(result, Failure)
    assert isinstance(result.error, RunAccessDenied)


def test_an_unknown_run_is_not_found() -> None:
    operation = LoadContinuationOptions(RunReader(None), FakeOptions())

    result = operation.apply(
        LoadContinuationOptionsRequest(RUN_ID, INITIATOR.issuer, INITIATOR.subject)
    )

    assert isinstance(result, Failure)
    assert isinstance(result.error, RunNotFound)
