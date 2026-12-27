"""The approval gets the narration, in a turn and at game start (STORY-024)."""

from __future__ import annotations

from story_game.application.contracts import Success
from story_game.application.llm import CandidateEntity, TurnChangeCandidate
from story_game.application.llm import WorldInitializationCandidate
from story_game.application.llm import StoryGenerationData
from story_game.application.world_approval.approve_initial_world import (
    ApproveInitialWorldRequest,
    build_approve_initial_world,
)
from story_game.domain import EntityKind
from tests.application import test_play_story_turn as turn

SPOKEN = "Maren sagt: „Ich bringe dir Brot.“"
BREAD = CandidateEntity("n1", EntityKind.ITEM, "Brot")


def test_a_turn_passes_its_narration_to_the_approval() -> None:
    operation, _ = turn.workflow(
        story_port=turn.FakeStoryPort(Success(StoryGenerationData(SPOKEN, ()))),
        extraction_port=turn.FakeExtractionPort(
            Success(TurnChangeCandidate(new_entities=(BREAD,)))
        ),
    )

    result = operation.apply(turn.request())

    assert isinstance(result, Success), result
    assert "Brot" not in {e.label for e in result.data.state.world.entities}


def test_the_initial_approval_takes_the_narration() -> None:
    world = build_approve_initial_world().apply(
        ApproveInitialWorldRequest(
            WorldInitializationCandidate(entities=(BREAD,)), narration=SPOKEN
        )
    ).data

    assert world.entities == ()
