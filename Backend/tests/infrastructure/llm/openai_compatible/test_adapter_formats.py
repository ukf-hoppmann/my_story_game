"""A provider or a single model can have its own wire format."""

from __future__ import annotations

from story_game.application import LLMGenerationCall, ModelSelection, Success
from story_game.application.llm import (
    GenerationOptions,
    StorySummaryRequest,
    StorySummaryText,
    SummarizedTurn,
)
from story_game.infrastructure.llm.openai_compatible.models import ChatMessage, ChatRequest
from story_game.infrastructure.llm.openai_compatible.providers import (
    ChatProvider,
    TaskFormats,
    adapters_by_provider,
)
from story_game.infrastructure.llm.openai_compatible.summary_adapter import (
    STANDARD_FORMAT,
    OpenAiCompatibleStorySummaryAdapter,
)
from story_game.infrastructure.llm.openai_compatible.task_adapter import WireFormat
from story_game.utils.logging.router import LogRouter

from .adapter_support import RecordingClient


def _format(marker: str) -> WireFormat:
    """An example format: its own request and its own reading of the answer."""

    return WireFormat(
        lambda call: ChatRequest(
            model=call.model_selection.model_id, messages=(ChatMessage("user", marker),), temperature=None, max_tokens=None
        ),
        lambda _call, response, _router: StorySummaryText(f"{marker}:{response.text}"),
    )


def _summarize(adapters, provider_id: str, model_id: str):
    return adapters[provider_id].summarize(
        LLMGenerationCall(
            ModelSelection(provider_id, model_id),
            GenerationOptions(),
            StorySummaryRequest(("Fasse zusammen.",), (SummarizedTurn("A", "B"),), "de"),
        )
    )


def test_a_model_format_wins_over_the_provider_format_and_leaves_others_alone() -> None:
    standard, special = RecordingClient("Text"), RecordingClient("Text")
    adapters = adapters_by_provider(
        OpenAiCompatibleStorySummaryAdapter,
        (
            ChatProvider("standard", "Standard", standard),
            ChatProvider(
                "beispiel",
                "Beispiel",
                special,
                formats=TaskFormats(summary=_format("anbieter")),
                model_formats={"beispiel/modell": TaskFormats(summary=_format("modell"))},
            ),
        ),
        LogRouter.silent(),
    )

    assert _summarize(adapters, "beispiel", "beispiel/modell") == Success(
        StorySummaryText("modell:Text")
    )
    assert special.request.messages[0].content == "modell"
    assert _summarize(adapters, "beispiel", "anderes/modell") == Success(
        StorySummaryText("anbieter:Text")
    )
    assert special.request.messages[0].content == "anbieter"
    assert _summarize(adapters, "standard", "beispiel/modell") == Success(StorySummaryText("Text"))
    assert standard.request == STANDARD_FORMAT.build_request(
        LLMGenerationCall(
            ModelSelection("standard", "beispiel/modell"),
            GenerationOptions(),
            StorySummaryRequest(("Fasse zusammen.",), (SummarizedTurn("A", "B"),), "de"),
        )
    )


def test_a_model_format_for_another_task_keeps_this_task_on_the_standard() -> None:
    client = RecordingClient("Text")
    adapters = adapters_by_provider(
        OpenAiCompatibleStorySummaryAdapter,
        (
            ChatProvider(
                "beispiel",
                "Beispiel",
                client,
                model_formats={"m": TaskFormats(story_generation=_format("erzählen"))},
            ),
        ),
        LogRouter.silent(),
    )

    assert _summarize(adapters, "beispiel", "m") == Success(StorySummaryText("Text"))
    assert client.request.messages[0].content == "Fasse zusammen."


def test_every_task_format_field_belongs_to_an_adapter() -> None:
    from dataclasses import fields

    from story_game.infrastructure.llm.openai_compatible.task_adapter import (
        OpenAiCompatibleTaskAdapter,
    )

    def leaves(cls):
        subclasses = cls.__subclasses__()
        return [leaf for sub in subclasses for leaf in leaves(sub)] if subclasses else [cls]

    # Importing the scene-image module registers its two adapter classes.
    import story_game.infrastructure.llm.openai_compatible.scene_image_adapters  # noqa: F401

    assert sorted(leaf.task for leaf in leaves(OpenAiCompatibleTaskAdapter)) == sorted(
        item.name for item in fields(TaskFormats)
    )
