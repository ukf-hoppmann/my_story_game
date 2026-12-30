"""The place a game starts at, also when the model only names it (STORY-024)."""

from __future__ import annotations

import pytest

from story_game.application.llm import CandidateEntity
from story_game.application.world_approval.approve_initial_world import (
    ApproveInitialWorld,
    ApproveInitialWorldRequest,
    build_approve_initial_world,
)
from story_game.application.world_approval.build_approve_world_changes import (
    build_approve_world_changes,
)
from story_game.domain import EntityKind
from tests.ids import sid
from tests.helpers.opening_candidate import opening_candidate

JORIN = CandidateEntity("jorin", EntityKind.CHARACTER, "Jorin", aliases=("der Schmied",))
CUP = CandidateEntity("becher", EntityKind.ITEM, "Becher")
TAVERN = CandidateEntity(
    "ort1", EntityKind.LOCATION, "Die Schenke", aliases=("Schankraum",)
)


def start(*refs: str, entities=(JORIN, CUP), operation=None):
    numbers = iter(range(100))
    operation = operation or build_approve_initial_world(
        lambda: sid(f"start-{next(numbers)}")
    )
    world = operation.apply(
        ApproveInitialWorldRequest(
            opening_candidate(entities=entities, scene_refs=refs)
        )
    ).data
    names = {entity.id: entity.label for entity in world.entities}
    return [names[entry] for entry in world.scene_location_ids], [
        entity.label
        for entity in world.entities
        if entity.kind is EntityKind.LOCATION
    ]


@pytest.mark.parametrize("ref", ["Die Schenke", "die schenke", "Schankraum"])
def test_a_scene_reference_matches_a_proposed_place_by_its_name(ref) -> None:
    assert start(ref, entities=(TAVERN,)) == (["Die Schenke"], ["Die Schenke"])


def test_an_unknown_name_becomes_the_place_and_the_scene() -> None:
    assert start("becher", "Die Schenke") == (["Die Schenke"], ["Die Schenke"])


def test_only_the_first_unknown_name_becomes_a_place() -> None:
    assert start("Die Schenke", "Der Hof") == (["Die Schenke"], ["Die Schenke"])


def test_no_place_is_made_when_an_entry_already_leads_to_one() -> None:
    assert start("Der Hof", "ort1", entities=(TAVERN,)) == (
        ["Die Schenke"],
        ["Die Schenke"],
    )


@pytest.mark.parametrize(
    "ref", ["e1", "n2", "ort_1", "ab", "12 34", "Jorin", "der Schmied", "jorin"]
)
def test_what_is_no_name_or_names_somebody_makes_no_place(ref) -> None:
    assert start(ref) == ([], [])


def test_the_rule_can_be_left_out() -> None:
    operation = ApproveInitialWorld(
        approve_world_changes=build_approve_world_changes(), start_scene=None
    )

    assert start("Die Schenke", operation=operation) == ([], [])
