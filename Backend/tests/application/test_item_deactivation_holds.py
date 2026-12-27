"""A deactivation falls only with something that is stored too (STORY-024)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from story_game.application.diagnostics import DropCause
from story_game.application.llm import (
    CandidateCondition,
    CandidateEntityUpdate,
    CandidateLifetime,
    CandidateLink,
    CandidateRemoval,
)
from story_game.domain import Condition, RelationKind
from tests.application.whereabouts_world import (
    Run,
    located,
    possesses,
    proposal,
    tavern,
)

GONE = (CandidateRemoval("e6"),)
STILL = ("deactivated_entities", 0, DropCause.STILL_IN_USE)


def update(**more) -> CandidateEntityUpdate:
    return CandidateEntityUpdate("e6", **more)


def momentary(name: str) -> CandidateCondition:
    return CandidateCondition(name, CandidateLifetime.MOMENTARY)


def cracked_cup():
    world = tavern()
    return replace(
        world,
        entities=tuple(
            replace(item, conditions=(Condition("gesprungen"),))
            if item.label == "Becher"
            else item
            for item in world.entities
        ),
    )


@pytest.mark.parametrize(
    "more",
    [
        {"entity_updates": (update(new_conditions=(momentary("angehoben"),)),)},
        {"entity_updates": (update(ended_conditions=("nass",)),)},
        {"entity_updates": (update(aliases=("becher",)),)},
        {"added_links": (located("e6", "nirgends"),)},
        {"added_links": (located("e6", "e1"),)},
        {"added_links": (possesses("e4", "e6"),)},
    ],
)
def test_what_is_not_stored_does_not_keep_an_item(more) -> None:
    run = Run(proposal(deactivated_entities=GONE, **{"added": more.pop("added_links", ()), **more}))

    assert STILL not in run.dropped
    assert "Becher" not in run.active()


@pytest.mark.parametrize(
    "more",
    [
        {"entity_updates": (update(new_conditions=(CandidateCondition("verbeult"),)),)},
        {"entity_updates": (update(aliases=("Pokal",)),)},
        {"added": (located("e6", "e4"),)},
        {"added": (located("e6", "e8"),)},
        {"added": (CandidateLink("e1", "e6", RelationKind.RELATED_TO, description="Erbe"),)},
    ],
)
def test_what_is_stored_keeps_an_item(more) -> None:
    run = Run(proposal(deactivated_entities=GONE, **more))

    assert STILL in run.dropped
    assert "Becher" in run.active()


def test_an_ended_condition_the_item_has_keeps_it() -> None:
    run = Run(
        proposal(
            deactivated_entities=GONE,
            entity_updates=(update(ended_conditions=("gesprungen",)),),
        ),
        cracked_cup(),
    )

    assert STILL in run.dropped
