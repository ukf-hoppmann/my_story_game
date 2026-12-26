"""A stored input either has a non-empty text or none at all."""

from __future__ import annotations

import pytest

from story_game.application.player_input import NewPlayerInput
from tests.ids import sid


def _new(text: str | None) -> NewPlayerInput:
    return NewPlayerInput(sid("input"), sid("run"), "issuer", "subject", text)


def test_an_input_may_have_no_text() -> None:
    assert _new(None).text is None


@pytest.mark.parametrize("empty", ["", "   "])
def test_an_empty_text_stays_invalid(empty: str) -> None:
    with pytest.raises(ValueError):
        _new(empty)
