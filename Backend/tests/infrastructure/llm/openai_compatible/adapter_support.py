"""Shared doubles and the adapter factory of the task adapter tests."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.infrastructure.llm.gemini import (
    GeminiInitialWorldExtractionAdapter,
    GeminiStoryGenerationAdapter,
    GeminiStoryInitializationAdapter,
    GeminiStorySummaryAdapter,
    GeminiTurnExtractionAdapter,
)
from story_game.infrastructure.llm.groq import (
    GroqInitialWorldExtractionAdapter,
    GroqStoryGenerationAdapter,
    GroqStoryInitializationAdapter,
    GroqStorySummaryAdapter,
    GroqTurnExtractionAdapter,
)
from story_game.infrastructure.llm.lmstudio import (
    LmStudioInitialWorldExtractionAdapter,
    LmStudioStoryGenerationAdapter,
    LmStudioStoryInitializationAdapter,
    LmStudioStorySummaryAdapter,
    LmStudioTurnExtractionAdapter,
)
from story_game.infrastructure.llm.openai_compatible.models import ChatRequest, ChatResponse


@dataclass(frozen=True, slots=True)
class Provider:
    provider_id: str
    label: str
    """Name in the message about an invalid answer."""
    adapter_name: str
    """Name in the message about a call for another provider."""


PROVIDERS = (
    Provider("lmstudio", "LM Studio", "LM-Studio"),
    Provider("groq", "Groq", "Groq"),
    Provider("gemini", "Gemini", "Gemini"),
)

_CLASSES = {
    "lmstudio": (
        LmStudioStoryGenerationAdapter,
        LmStudioStoryInitializationAdapter,
        LmStudioInitialWorldExtractionAdapter,
        LmStudioTurnExtractionAdapter,
        LmStudioStorySummaryAdapter,
    ),
    "groq": (
        GroqStoryGenerationAdapter,
        GroqStoryInitializationAdapter,
        GroqInitialWorldExtractionAdapter,
        GroqTurnExtractionAdapter,
        GroqStorySummaryAdapter,
    ),
    "gemini": (
        GeminiStoryGenerationAdapter,
        GeminiStoryInitializationAdapter,
        GeminiInitialWorldExtractionAdapter,
        GeminiTurnExtractionAdapter,
        GeminiStorySummaryAdapter,
    ),
}


def story_generation_adapter(provider: Provider, client, router=None):
    return _CLASSES[provider.provider_id][0](client, router)


def story_initialization_adapter(provider: Provider, client, router=None):
    return _CLASSES[provider.provider_id][1](client, router)


def initial_extraction_adapter(provider: Provider, client, router=None):
    return _CLASSES[provider.provider_id][2](client, router)


def turn_extraction_adapter(provider: Provider, client, router=None):
    return _CLASSES[provider.provider_id][3](client, router)


def summary_adapter(provider: Provider, client, router=None):
    return _CLASSES[provider.provider_id][4](client, router)


class RecordingClient:
    """Answers every request with one text, or raises the set error."""

    def __init__(self, response_text: str = "", *, error: Exception | None = None) -> None:
        self.response_text = response_text
        self.error = error
        self.request: ChatRequest | None = None

    def complete(self, request: ChatRequest) -> ChatResponse:
        self.request = request
        if self.error is not None:
            raise self.error
        return ChatResponse(self.response_text, "stop", call_id="call-1")
