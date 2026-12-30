from __future__ import annotations

import pytest

from story_game.application.world_approval.derive_fact_visibility import (
    DeriveFactVisibility,
    DeriveFactVisibilityRequest,
)
from story_game.domain import Visibility
from tests.ids import sid


MIRA = sid("mira")
JONAS = sid("jonas")
LIO = sid("lio")


@pytest.mark.parametrize(
    ("secret", "knowers", "players", "expected"),
    [
        (False, (), (), Visibility.public()),
        (False, (JONAS,), (MIRA,), Visibility.public()),
        (True, (JONAS, MIRA), (MIRA,), Visibility.player_known()),
        (True, (LIO, JONAS), (MIRA,), Visibility.actor_known(LIO)),
        (True, (JONAS,), (), Visibility.actor_known(JONAS)),
        (True, (), (MIRA,), Visibility.director_only()),
    ],
)
def test_visibility_follows_secrecy_knowers_and_players(
    secret, knowers, players, expected
) -> None:
    result = DeriveFactVisibility().apply(
        DeriveFactVisibilityRequest(secret, knowers, frozenset(players))
    )

    assert result.data == expected
