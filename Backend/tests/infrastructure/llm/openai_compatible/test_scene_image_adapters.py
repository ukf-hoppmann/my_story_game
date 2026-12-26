from __future__ import annotations

import pytest

from story_game.application import Failure, Success
from story_game.application.llm import (
    CompactImagePromptRequest,
    GenerationOptions,
    LLMErrorKind,
    LLMGenerationCall,
    ModelSelection,
    SceneImageCharacterContext,
    SceneImageConditionContext,
    SceneImageItemContext,
    SceneImageLocationContext,
    SceneImagePromptRequest,
    SceneImageWorldContext,
    SummarizedTurn,
)
from story_game.infrastructure.llm.openai_compatible import (
    ChatResponse,
    TransportError,
    TransportErrorKind,
)
from story_game.infrastructure.llm.openai_compatible.scene_image_adapters import (
    OpenAiCompatibleCompactImagePromptAdapter,
    OpenAiCompatibleSceneImagePromptAdapter,
)
from story_game.infrastructure.llm.provider_router import (
    RoutingCompactImagePromptAdapter,
    RoutingSceneImagePromptAdapter,
)
from tests.infrastructure.log_capture import CapturedLogs


class FakeClient:
    def __init__(self, response=None, error=None) -> None:
        self.response = response or ChatResponse("A warm tavern.", "stop")
        self.error = error
        self.request = None

    def complete(self, request):
        self.request = request
        if self.error:
            raise self.error
        return self.response


def prompt_call(provider="gemini") -> LLMGenerationCall[SceneImagePromptRequest]:
    return LLMGenerationCall(
        ModelSelection(provider, "image-model"),
        GenerationOptions(temperature=0.7, max_output_tokens=300),
        SceneImagePromptRequest(
            ("Write an image prompt.",),
            (SummarizedTurn("Ich trete ein.", "Maren betritt die Taverne."),),
            "de",
        ),
    )


WORLD = SceneImageWorldContext(
    location=SceneImageLocationContext("Wirtshaus", "Niedrige Stube mit Kaminfeuer."),
    characters=(
        SceneImageCharacterContext(
            "Maren",
            "28 Jahre alt, dunkle Locken.",
            (SceneImageConditionContext("verletzt", "Schnitt am Arm"),),
            (SceneImageItemContext("Silberschwert", "Schlanke Klinge"), SceneImageItemContext("Hemd")),
        ),
        SceneImageCharacterContext("Alma", age="um die 70", appearance="grauer Zopf"),
    ),
)


def world_call() -> LLMGenerationCall[SceneImagePromptRequest]:
    return LLMGenerationCall(
        ModelSelection("gemini", "image-model"),
        GenerationOptions(),
        SceneImagePromptRequest(
            ("Write an image prompt.",),
            (SummarizedTurn("Ich trete ein.", "Maren betritt die Taverne."),),
            "de",
            WORLD,
        ),
    )


def compact_call(provider="gemini") -> LLMGenerationCall[CompactImagePromptRequest]:
    return LLMGenerationCall(
        ModelSelection(provider, "image-model"),
        GenerationOptions(),
        CompactImagePromptRequest(("Shorten.",), "A very long prompt", 60),
    )


def test_the_prompt_request_carries_system_prompt_language_and_turns() -> None:
    client = FakeClient()

    result = OpenAiCompatibleSceneImagePromptAdapter(client, "gemini", "Gemini").write(prompt_call())

    assert isinstance(result, Success) and result.data.text == "A warm tavern."
    request = client.request
    assert request.model == "image-model"
    assert (request.temperature, request.max_tokens) == (0.7, 300)
    assert request.messages[0].role == "system"
    assert request.messages[0].content == "Write an image prompt."
    user = request.messages[1].content
    assert "[language]\nde" in user
    assert "Spieler: Ich trete ein." in user and "Erzählung: Maren betritt die Taverne." in user
    assert request.response_format is None


def test_the_compact_request_carries_the_prompt_and_the_word_limit() -> None:
    client = FakeClient(ChatResponse("tavern, fire", "stop"))

    result = OpenAiCompatibleCompactImagePromptAdapter(client, "gemini", "Gemini").compact(
        compact_call()
    )

    assert result.data.text == "tavern, fire"
    user = client.request.messages[1].content
    assert "[max_words]\n60" in user and "A very long prompt" in user


def test_wrapping_quotes_are_removed_from_the_answer() -> None:
    client = FakeClient(ChatResponse('  "A warm tavern."  ', "stop"))

    result = OpenAiCompatibleSceneImagePromptAdapter(client, "gemini", "Gemini").write(prompt_call())

    assert result.data.text == "A warm tavern."


def test_an_empty_answer_is_an_invalid_response() -> None:
    client = FakeClient(ChatResponse("   ", "stop"))

    result = OpenAiCompatibleSceneImagePromptAdapter(client, "gemini", "Gemini").write(prompt_call())

    assert isinstance(result, Failure)
    assert result.error.kind is LLMErrorKind.INVALID_RESPONSE


def test_a_transport_error_becomes_an_llm_error() -> None:
    client = FakeClient(error=TransportError(TransportErrorKind.TIMEOUT, "slow"))

    result = OpenAiCompatibleSceneImagePromptAdapter(client, "gemini", "Gemini").write(prompt_call())

    assert isinstance(result, Failure)
    assert result.error.kind is LLMErrorKind.TIMEOUT


def test_a_call_for_another_provider_is_rejected_without_a_request() -> None:
    client = FakeClient()

    result = OpenAiCompatibleSceneImagePromptAdapter(client, "gemini", "Gemini").write(
        prompt_call("groq")
    )

    assert result.error.kind is LLMErrorKind.CONFIGURATION
    assert client.request is None


@pytest.mark.parametrize("which", ["write", "compact"])
def test_the_routers_pick_the_adapter_by_provider_and_reject_unknown_ones(which: str) -> None:
    gemini_client, groq_client = FakeClient(), FakeClient()
    if which == "write":
        router = RoutingSceneImagePromptAdapter(
            {
                "gemini": OpenAiCompatibleSceneImagePromptAdapter(gemini_client, "gemini", "Gemini"),
                "groq": OpenAiCompatibleSceneImagePromptAdapter(groq_client, "groq", "Groq"),
            }
        )
        call, other = prompt_call("groq"), prompt_call("unknown")
        use = router.write
    else:
        router = RoutingCompactImagePromptAdapter(
            {
                "gemini": OpenAiCompatibleCompactImagePromptAdapter(gemini_client, "gemini", "Gemini"),
                "groq": OpenAiCompatibleCompactImagePromptAdapter(groq_client, "groq", "Groq"),
            }
        )
        call, other = compact_call("groq"), compact_call("unknown")
        use = router.compact

    assert isinstance(use(call), Success)
    assert groq_client.request is not None and gemini_client.request is None
    assert use(other).error.kind is LLMErrorKind.CONFIGURATION


def test_the_world_section_follows_the_turns_and_says_the_texts_win() -> None:
    client = FakeClient()

    OpenAiCompatibleSceneImagePromptAdapter(client, "gemini", "Gemini").write(world_call())

    user = client.request.messages[1].content
    assert user.index("[turns]") < user.index("[world]")
    world = user.split("[world]\n", 1)[1]
    assert "Die Züge unter [turns] sind maßgeblich" in world
    assert "widerspricht" in world.lower()
    assert "Ort: Wirtshaus – Niedrige Stube mit Kaminfeuer." in world
    assert "Figur: Maren – 28 Jahre alt, dunkle Locken." in world
    assert "Zustände: verletzt (Schnitt am Arm)" in world
    assert "Besitz: Silberschwert (Schlanke Klinge), Hemd" in world
    assert "Figur: Alma\n  Alter: um die 70\n  Aussehen: grauer Zopf" in world
    assert "Geschlecht" not in world


def test_without_world_data_the_request_has_no_world_section() -> None:
    client = FakeClient()

    OpenAiCompatibleSceneImagePromptAdapter(client, "gemini", "Gemini").write(prompt_call())

    assert "[world]" not in client.request.messages[1].content


def test_a_turn_without_input_has_no_player_line_in_the_image_prompt_request() -> None:
    call = LLMGenerationCall(
        ModelSelection("gemini", "image-model"),
        GenerationOptions(),
        SceneImagePromptRequest(
            ("Write an image prompt.",),
            (SummarizedTurn(None, "Odo zündet die Lampe an."),),
            "de",
        ),
    )
    client = FakeClient()

    OpenAiCompatibleSceneImagePromptAdapter(client, "gemini", "Gemini").write(call)

    user = client.request.messages[1].content
    assert "[turn 1]\nErzählung: Odo zündet die Lampe an." in user
    assert "Spieler:" not in user


@pytest.mark.parametrize(
    "adapter_class, method, make_call",
    [
        (OpenAiCompatibleSceneImagePromptAdapter, "write", prompt_call),
        (OpenAiCompatibleCompactImagePromptAdapter, "compact", compact_call),
    ],
)
@pytest.mark.parametrize(
    "provider_id, label", [("lmstudio", "LM Studio"), ("groq", "Groq"), ("gemini", "Gemini")]
)
def test_an_invalid_image_prompt_is_logged_without_the_answer_text(
    adapter_class, method, make_call, provider_id, label
) -> None:
    logs = CapturedLogs()
    client = FakeClient(ChatResponse('""', "stop", call_id="call-7"))
    adapter = adapter_class(client, provider_id, label, logs.router)

    result = getattr(adapter, method)(make_call(provider_id))
    foreign = getattr(adapter, method)(make_call("openai"))

    assert result.error.message == f"{label} hat keinen gültigen Bildprompt geliefert."
    adapter_name = label.replace(" ", "-")
    assert foreign.error.message == (
        f"Der {adapter_name}-Adapter wurde mit einem anderen Provider aufgerufen."
    )
    (entry,) = logs.entries
    assert entry["event"] == "llm.response_invalid"
    assert (entry["call_id"], entry["call_type"], entry["model"]) == (
        "call-7",
        "unstructured",
        "image-model",
    )
    assert entry["chars"] == 2
    assert not {"text", "content", "body"} & entry.keys()
