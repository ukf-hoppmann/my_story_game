from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest

from story_game.application.contracts import Failure, Success


@pytest.mark.parametrize(
    ("result", "attribute"),
    [(Success("value"), "data"), (Failure("error"), "error")],
)
def test_operation_results_are_immutable(result: object, attribute: str) -> None:
    with pytest.raises(FrozenInstanceError):
        setattr(result, attribute, "changed")


@pytest.mark.parametrize("options", [(), ("", "  ")])
def test_generation_results_may_carry_no_continuation_options(options: tuple[str, ...]) -> None:
    from story_game.application.llm import InitialStoryText, StoryGenerationData

    assert StoryGenerationData("Das Ende.", options).continuation_options == ()
    assert InitialStoryText("Der Anfang.", options).continuation_options == ()
