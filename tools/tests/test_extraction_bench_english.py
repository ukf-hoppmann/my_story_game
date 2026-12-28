"""V5 (V4 mit englischen Anweisungen), mit Test-Welt und Modell-Doppel."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from story_game.application.llm import (
    ExtractionPart,
    GenerationOptions,
    LLMGenerationCall,
    ModelSelection,
    TurnExtractionRequest,
)
from story_game.infrastructure.llm import FilePromptPackageCatalog
from story_game.infrastructure.llm.openai_compatible import turn_extraction_wire
from story_game.infrastructure.llm.openai_compatible.models import ChatResponse

from tools.extraction_bench import english
from tools.extraction_bench.variants import REGISTRY
from tools.tests import extraction_bench_support as s
from tools.tests.test_extraction_bench import run_once

PART_NAMES = {
    "turn_changes_entities": "entities",
    "turn_changes_relations": "relations",
    "turn_changes_facts": "facts",
}


def empty_by_schema(client: s.FakeClient, request: Any) -> ChatResponse:
    client.requests.append(request)
    client._recorder.status = 200
    properties = request.response_format.schema["properties"]
    return ChatResponse(json.dumps({name: [] for name in properties}), "stop", "call1")


def requests_by_part(client: s.FakeClient) -> dict[str, Any]:
    return {PART_NAMES[r.response_format.name]: r for r in client.requests}


def run_variant(tmp_path: Path, monkeypatch, variant: str) -> tuple[dict[str, Any], dict[str, Any]]:
    monkeypatch.setattr(s.FakeClient, "complete", empty_by_schema)
    (tmp_path / variant).mkdir()
    bench, _, _, client = run_once(tmp_path / variant, ["unbenutzt"], variants=variant)
    (row,) = [json.loads(x) for x in bench.read_text(encoding="utf-8").splitlines()]
    return requests_by_part(client), row


def test_v5_sends_the_english_texts_with_the_same_world_narration_and_schema_as_v4(
    tmp_path: Path, monkeypatch
) -> None:
    german, _ = run_variant(tmp_path, monkeypatch, "V4")
    translated, row = run_variant(tmp_path, monkeypatch, "V5")

    assert row["variant"] == "V5" and row["result"]["valid"] and len(row["calls"]) == 3
    assert set(translated) == {"entities", "relations", "facts"}
    for part, request in translated.items():
        system = request.messages[0].content
        assert english.text(f"worldstate_extraction_{part}") in system
        assert english.text(english.COMBINED) in system
        assert request.messages[1] == german[part].messages[1]  # Weltausschnitt und Erzählung
        assert request.response_format == german[part].response_format
        assert "Deine Frage" in german[part].messages[0].content  # V4 bleibt deutsch
        assert "Deine Frage" not in system and "Prüfe alle relevanten" not in system
        assert "language of the narration" in system


def test_the_english_catalog_replaces_only_the_four_texts() -> None:
    inner = FilePromptPackageCatalog(s.PROMPTS)
    before = inner.load("story.base", "1")
    after = english.EnglishCatalog(inner).load("story.base", "1")

    changed = {t.id for t, u in zip(before.tasks, after.tasks, strict=True) if t != u}
    assert changed == {
        "worldstate_extraction_entities",
        "worldstate_extraction_relations",
        "worldstate_extraction_facts",
    }
    assert after.directives == before.directives
    assert [c.id for c, d in zip(before.categories, after.categories, strict=True) if c != d] == [
        "extraction"
    ]


def fixed_words(node: object, found: set[str]) -> set[str]:
    if isinstance(node, dict):
        found.update(x for x in node.get("enum", []) if isinstance(x, str))
        if isinstance(node.get("const"), str):
            found.add(node["const"])
        for value in node.values():
            fixed_words(value, found)
    elif isinstance(node, list):
        for value in node:
            fixed_words(value, found)
    return found


@pytest.mark.parametrize("part", list(ExtractionPart))
def test_every_fixed_answer_word_of_a_part_is_named_in_its_english_prompt(
    part: ExtractionPart,
) -> None:
    call = LLMGenerationCall(
        model_selection=ModelSelection("lmstudio", "m"),
        generation_options=GenerationOptions(0.3, 100),
        request=TurnExtractionRequest(("x",), "n", "w", "de", parts=(part,)),
    )
    words = fixed_words(turn_extraction_wire.build_request(call).response_format.schema, set())
    prompt = english.text(f"worldstate_extraction_{part.value}")

    assert words
    assert sorted(word for word in words if word not in prompt) == []


def changed_catalog(task_id: str):
    class Changed:
        def load(self, package_id: str, version: str):
            package = FilePromptPackageCatalog(s.PROMPTS).load(package_id, version)
            tasks = tuple(
                replace(task, text=task.text + " Neu.") if task.id == task_id else task
                for task in package.tasks
            )
            return replace(package, tasks=tasks)

    return Changed()


def test_the_translations_match_the_german_sources() -> None:
    assert english.stale_sources(FilePromptPackageCatalog(s.PROMPTS), "story.base", "1") == []


def test_whitespace_alone_does_not_make_a_source_stale() -> None:
    class Reflowed:
        def load(self, package_id: str, version: str):
            package = FilePromptPackageCatalog(s.PROMPTS).load(package_id, version)
            tasks = tuple(replace(t, text=t.text.replace(" ", "\n  ")) for t in package.tasks)
            return replace(package, tasks=tasks)

    assert english.stale_sources(Reflowed(), "story.base", "1") == []


@pytest.mark.parametrize("variant, warned", [("V5", True), ("V4", False)])
def test_run_names_changed_german_sources_and_continues_only_for_v5(
    tmp_path: Path, monkeypatch, variant: str, warned: bool
) -> None:
    monkeypatch.setattr(s.FakeClient, "complete", empty_by_schema)
    real = s.services

    def services(*args: Any, **kwargs: Any):
        built, client = real(*args, **kwargs)
        return replace(built, catalog=changed_catalog("worldstate_extraction_facts")), client

    monkeypatch.setattr(s, "services", services)

    _, _, written, _ = run_once(tmp_path, ["unbenutzt"], variants=variant, repeat=2)

    out = (tmp_path / "out.txt").read_text(encoding="utf-8")
    assert written == 2
    assert out.count("worldstate_extraction_facts") == (1 if warned else 0)
    assert "worldstate_extraction_entities" not in out


def test_v5_is_registered() -> None:
    assert REGISTRY["V5"].id == "V5"
