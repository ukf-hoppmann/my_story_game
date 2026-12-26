from __future__ import annotations

from story_game.application import LLMGenerationCall, ModelSelection
from story_game.application.llm import GenerationOptions, StorySummaryRequest, SummarizedTurn
from story_game.infrastructure.llm.openai_compatible.summary_wire import build_request


def test_a_turn_without_input_has_no_player_line() -> None:
    call = LLMGenerationCall(
        ModelSelection("lmstudio", "local/summary-model"),
        GenerationOptions(),
        StorySummaryRequest(
            ("Fasse zusammen.",),
            (
                SummarizedTurn("Ich klopfe.", "Brina öffnet."),
                SummarizedTurn(None, "Odo tritt dazu."),
            ),
            "de",
        ),
    )

    user = build_request(call).messages[1].content

    assert "[turn 1]\nSpieler: Ich klopfe.\nErzählung: Brina öffnet." in user
    assert "[turn 2]\nErzählung: Odo tritt dazu." in user
