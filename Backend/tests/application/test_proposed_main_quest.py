"""The stages of a proposed quest: whatever the model sends, the quest stays."""

from __future__ import annotations

import pytest

from story_game.application.initialization_models import (
    ProposedMainQuest,
    ProposedStage,
)


def _stages(*stages: ProposedStage) -> tuple[ProposedStage, ...]:
    return ProposedMainQuest("Schatz finden", "Er liegt vergraben.", stages).stages


def test_a_quest_without_stages_has_one_from_its_title() -> None:
    assert _stages() == (ProposedStage("Schatz finden", 1),)


def test_blank_stages_are_dropped() -> None:
    assert _stages(ProposedStage("  ", 2), ProposedStage(" Karte lesen ", 2)) == (
        ProposedStage("Karte lesen", 2),
    )
    assert _stages(ProposedStage("", 3)) == (ProposedStage("Schatz finden", 1),)


def test_only_the_first_three_stages_are_kept() -> None:
    stages = _stages(*(ProposedStage(f"Etappe {n}", 1) for n in range(1, 6)))

    assert [stage.text for stage in stages] == ["Etappe 1", "Etappe 2", "Etappe 3"]


@pytest.mark.parametrize(("given", "kept"), [(-2, 1), (0, 1), (3, 3), (5, 5), (12, 5)])
def test_the_target_is_limited_to_one_to_five(given: int, kept: int) -> None:
    assert _stages(ProposedStage("Siegel finden", given)) == (
        ProposedStage("Siegel finden", kept),
    )
