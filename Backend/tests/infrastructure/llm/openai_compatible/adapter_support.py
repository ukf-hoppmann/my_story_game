"""Shared doubles and the adapter factory of the task adapter tests."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.infrastructure.llm.openai_compatible.main_quest_adapters import (
    OpenAiCompatibleMainQuestCheckAdapter,
    OpenAiCompatibleMainQuestDerivationAdapter,
)
from story_game.infrastructure.llm.openai_compatible.initial_extraction_adapter import (
    OpenAiCompatibleInitialWorldExtractionAdapter,
)
from story_game.infrastructure.llm.openai_compatible.models import ChatRequest, ChatResponse
from story_game.infrastructure.llm.openai_compatible.story_generation_adapter import (
    OpenAiCompatibleStoryGenerationAdapter,
)
from story_game.infrastructure.llm.openai_compatible.story_initialization_adapter import (
    OpenAiCompatibleStoryInitializationAdapter,
)
from story_game.infrastructure.llm.openai_compatible.summary_adapter import (
    OpenAiCompatibleStorySummaryAdapter,
)
from story_game.infrastructure.llm.openai_compatible.turn_extraction_adapter import (
    OpenAiCompatibleTurnExtractionAdapter,
)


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

def story_generation_adapter(provider: Provider, client, router=None):
    return OpenAiCompatibleStoryGenerationAdapter(client, provider.provider_id, provider.label, router)


def story_initialization_adapter(provider: Provider, client, router=None):
    return OpenAiCompatibleStoryInitializationAdapter(client, provider.provider_id, provider.label, router)


def initial_extraction_adapter(provider: Provider, client, router=None):
    return OpenAiCompatibleInitialWorldExtractionAdapter(client, provider.provider_id, provider.label, router)


def turn_extraction_adapter(provider: Provider, client, router=None):
    return OpenAiCompatibleTurnExtractionAdapter(client, provider.provider_id, provider.label, router)


def summary_adapter(provider: Provider, client, router=None):
    return OpenAiCompatibleStorySummaryAdapter(client, provider.provider_id, provider.label, router)


def main_quest_check_adapter(provider: Provider, client, router=None):
    return OpenAiCompatibleMainQuestCheckAdapter(client, provider.provider_id, provider.label, router)


def main_quest_derivation_adapter(provider: Provider, client, router=None):
    return OpenAiCompatibleMainQuestDerivationAdapter(client, provider.provider_id, provider.label, router)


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
