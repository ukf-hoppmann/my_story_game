from __future__ import annotations

import pytest

from story_game.application import Failure, Success
from story_game.application.llm import (
    LLMErrorKind,
    ObsoleteEntry,
    ObsoleteReason,
    WorldTidyRequest,
    WorldTidyVerdict,
)

from .adapter_support import Provider, RecordingClient, world_tidy_adapter
from .test_main_quest_adapters import _call

REQUEST = WorldTidyRequest(
    ("Prüfe.",),
    "de",
    ("f1: Die Tür steht offen.",),
    ("i1: Apfel (item)",),
    "Jonas finden",
    ("Was war.",),
    ("Eins.", "Zwei."),
)


def answer(provider: Provider, text: str):
    client = RecordingClient(text)
    return world_tidy_adapter(provider, client).find(_call(provider, REQUEST)), client


def test_the_call_sends_the_entries_and_reads_the_answer(provider: Provider) -> None:
    result, client = answer(
        provider,
        '{"obsolete": [{"handle": "f1", "reason": "erledigt"},'
        ' {"handle": "zz9", "reason": "belanglos"}]}',
    )

    assert result == Success(
        WorldTidyVerdict(
            (
                ObsoleteEntry("f1", ObsoleteReason.DONE),
                ObsoleteEntry("zz9", ObsoleteReason.IRRELEVANT),
            )
        )
    )
    request = client.request
    assert request.response_format.name == "world_tidy"
    schema = request.response_format.schema
    assert set(schema["required"]) == {"obsolete"}
    (item,) = schema["$defs"].values()
    assert set(item["required"]) == {"handle", "reason"}
    assert item["properties"]["reason"]["enum"] == ["erledigt", "ueberholt", "belanglos"]
    assert item["additionalProperties"] is False
    assert request.messages[0].content == "Prüfe."
    assert request.messages[1].content == (
        "[language]\nde\n\n"
        "[main_quest]\nJonas finden\n\n"
        "[facts]\nf1: Die Tür steht offen.\n\n"
        "[items]\ni1: Apfel (item)\n\n"
        "[summary]\nWas war.\n\n"
        "[narration]\nEins.\n\nZwei."
    )


@pytest.mark.parametrize(
    "text",
    [
        '{"obsolete": []}',
        '{"obsolete": "nichts"}',
        '{"obsolete": [null, {"handle": "f1", "reason": "egal"}, {"reason": "erledigt"}]}',
    ],
)
def test_an_empty_or_partly_unusable_answer_names_nothing(
    provider: Provider, text: str
) -> None:
    result, _ = answer(provider, text)

    assert result == Success(WorldTidyVerdict(()))


@pytest.mark.parametrize("text", ["", '{"obsolete": [', "{}", '{"other": 1}'])
def test_a_broken_answer_is_an_invalid_response(provider: Provider, text: str) -> None:
    result, _ = answer(provider, text)

    assert isinstance(result, Failure)
    assert result.error.kind is LLMErrorKind.INVALID_RESPONSE
