from __future__ import annotations

from story_game.application import LLMGenerationCall, ModelSelection, Success
from story_game.application.llm import (
    GenerationOptions,
    StorySummaryRequest,
    StorySummaryText,
    SummarizedTurn,
)

from .adapter_support import Provider, RecordingClient, summary_adapter


def test_adapter_maps_turns_and_returns_the_summary_text(provider: Provider) -> None:
    client = RecordingClient("Brina öffnete die Tür.")

    result = summary_adapter(provider, client).summarize(
        LLMGenerationCall(
            ModelSelection(provider.provider_id, "local/summary-model"),
            GenerationOptions(temperature=0.3, max_output_tokens=200),
            StorySummaryRequest(
                ("Fasse zusammen.",), (SummarizedTurn("Ich klopfe.", "Brina öffnet."),), "de"
            ),
        )
    )

    assert result == Success(StorySummaryText("Brina öffnete die Tür."))
    request = client.request
    assert request is not None
    assert request.model == "local/summary-model"
    assert (request.temperature, request.max_tokens) == (0.3, 200)
    assert request.response_format is None
    assert request.messages[0].content == "Fasse zusammen."
    assert "Spieler: Ich klopfe.\nErzählung: Brina öffnet." in request.messages[1].content
