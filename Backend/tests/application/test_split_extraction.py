"""Turn extraction split into parallel calls (TASK-055)."""

from __future__ import annotations

import threading
import time
from dataclasses import replace
from pathlib import Path

import pytest

from story_game.application import Failure, Success
from story_game.application.extract_story_turn_changes import (
    ExtractStoryTurnChanges,
    ExtractStoryTurnChangesRequest,
    build_extract_story_turn_changes,
)
from story_game.application.llm import (
    CandidateEntity,
    CandidateFact,
    CandidateKnowledge,
    CandidateLifetime,
    CandidateLink,
    CandidateRemoval,
    CandidateSceneReference,
    ExtractionPart,
    ExtractionPromptSelectionResolver,
    LLMError,
    LLMErrorKind,
    TurnChangeCandidate,
)
from story_game.application.merge_extraction_parts import (
    MergeExtractionParts,
    MergeExtractionPartsRequest,
    PartCandidate,
)
from story_game.application.turn_call_pool import TurnCallPool
from story_game.domain import EntityKind, RelationKind
from story_game.infrastructure.llm import FilePromptPackageCatalog
from story_game.utils.logging import log_context
from tests.application.test_extract_story_turn_changes import (
    FixedConfigurationResolver,
    request,
)

PROMPT_ROOT = Path(__file__).parents[2] / "prompts"
E, R, F = ExtractionPart.ENTITIES, ExtractionPart.RELATIONS, ExtractionPart.FACTS
HUT = CandidateEntity("n1", EntityKind.LOCATION, "Die Hütte", aliases=("Kate",))


class PartExtractor:
    """Answers per requested parts; ``failures`` counts failing tries per parts."""

    def __init__(self, answers=None, failures=None, together: int = 0) -> None:
        self.answers = answers or {}
        self.failures = dict(failures or {})
        self.calls = []
        self.contexts = []
        self._barrier = threading.Barrier(together) if together else None

    def extract(self, call):
        parts = call.request.parts
        self.calls.append(call)
        self.contexts.append(log_context.current())
        if self._barrier is not None:
            self._barrier.wait(timeout=5)
        if self.failures.get(parts, 0) > 0:
            self.failures[parts] -= 1
            return Failure(LLMError(LLMErrorKind.UNAVAILABLE, "weg"))
        return Success(self.answers.get(parts, TurnChangeCandidate()))


def operation(extractor, parts: int) -> ExtractStoryTurnChanges:
    return build_extract_story_turn_changes(
        ExtractionPromptSelectionResolver(FilePromptPackageCatalog(PROMPT_ROOT)),
        FixedConfigurationResolver(),
        extractor,
        parts=parts,
    )


@pytest.mark.parametrize(
    ("parts", "expected"),
    [(1, {(E, R, F)}), (2, {(E, R), (F,)}), (3, {(E,), (R,), (F,)})],
)
def test_the_number_of_parts_decides_the_calls(parts, expected) -> None:
    extractor = PartExtractor()

    assert isinstance(operation(extractor, parts).apply(request()), Success)

    assert {call.request.parts for call in extractor.calls} == expected
    assert len(extractor.calls) == parts


@pytest.mark.parametrize("parts", [0, 4])
def test_other_numbers_of_parts_are_rejected(parts) -> None:
    with pytest.raises(ValueError):
        operation(PartExtractor(), parts)


def test_each_part_gets_only_its_sections_and_its_own_prompt() -> None:
    extractor = PartExtractor()

    operation(extractor, 3).apply(request())

    by_part = {call.request.parts: call.request for call in extractor.calls}
    headers = {
        part: [line for line in call.world_state.split("\n") if line.startswith("[")]
        for part, call in by_part.items()
    }
    assert headers == {
        (E,): ["[scene]", "[register]", "[entities]"],
        (R,): ["[scene]", "[register]", "[relations]"],
        (F,): ["[register]", "[facts]"],
    }
    registers = {
        next(b for b in call.world_state.split("\n\n") if b.startswith("[register]"))
        for call in by_part.values()
    }
    assert len(registers) == 1
    prompts = {call.system_prompts[0] for call in by_part.values()}
    assert len(prompts) == 3


def test_the_calls_run_at_the_same_time_and_keep_the_log_context() -> None:
    extractor = PartExtractor(together=3)

    with log_context.bind(run_id="r-1"):
        result = operation(extractor, 3).apply(request())

    assert isinstance(result, Success)
    assert [context["run_id"] for context in extractor.contexts] == ["r-1"] * 3


def test_a_failed_part_is_retried_once_and_only_that_one() -> None:
    extractor = PartExtractor(failures={(F,): 1})

    assert isinstance(operation(extractor, 3).apply(request()), Success)

    called = [call.request.parts for call in extractor.calls]
    assert called.count((F,)) == 2
    assert called.count((E,)) == called.count((R,)) == 1


def test_a_part_that_fails_twice_fails_the_extraction() -> None:
    extractor = PartExtractor(failures={(R,): 2})

    assert isinstance(operation(extractor, 3).apply(request()), Failure)
    assert [c.request.parts for c in extractor.calls].count((R,)) == 2


def test_one_part_is_never_retried() -> None:
    extractor = PartExtractor(failures={(E, R, F): 1})

    assert isinstance(operation(extractor, 1).apply(request()), Failure)
    assert len(extractor.calls) == 1


def merge(entities, relations=TurnChangeCandidate(), facts=TurnChangeCandidate()):
    result = MergeExtractionParts().apply(
        MergeExtractionPartsRequest(
            (
                PartCandidate((E,), entities),
                PartCandidate((R,), relations),
                PartCandidate((F,), facts),
            ),
            frozenset({"e1", "e2"}),
        )
    )
    assert isinstance(result, Success)
    return result.data


def test_names_of_new_entities_become_their_local_reference() -> None:
    merged = merge(
        TurnChangeCandidate(new_entities=(HUT,)),
        TurnChangeCandidate(
            added_links=(
                CandidateLink("e1", " die hütte ", RelationKind.LOCATED_IN),
                CandidateLink("e2", "KATE", RelationKind.LOCATED_IN),
            ),
        ),
        TurnChangeCandidate(added_facts=(CandidateFact("Sie brennt.", "Die Hütte"),)),
    )

    assert merged.added_links[0].target_ref == "n1"
    assert merged.added_links[0].source_ref == "e1"
    assert merged.added_links[1].target_ref == "n1"
    assert merged.added_facts[0].subject_ref == "n1"
    assert merged.new_entities == (HUT,)


@pytest.mark.parametrize(
    "new_entities",
    [(), (HUT, CandidateEntity("n2", EntityKind.LOCATION, "die Hütte"))],
)
def test_no_or_two_matches_stay_unresolved(new_entities) -> None:
    merged = merge(
        TurnChangeCandidate(new_entities=new_entities),
        TurnChangeCandidate(
            added_links=(CandidateLink("e1", "Die Hütte", RelationKind.LOCATED_IN),)
        ),
    )

    assert merged.added_links[0].target_ref == "Die Hütte"


def test_a_guessed_local_reference_of_another_part_does_not_connect() -> None:
    merged = merge(
        TurnChangeCandidate(new_entities=(HUT,)),
        TurnChangeCandidate(
            added_links=(CandidateLink("e1", "n1", RelationKind.LOCATED_IN),)
        ),
    )

    assert merged.added_links[0].target_ref != "n1"


def test_the_scene_comes_from_the_part_that_creates_places() -> None:
    merged = merge(
        TurnChangeCandidate(new_entities=(HUT,), scene=(CandidateSceneReference("n1"),)),
        TurnChangeCandidate(scene=(CandidateSceneReference("e2"),)),
    )

    assert [item.reference for item in merged.scene] == ["n1"]


def test_each_area_comes_only_from_the_part_that_owns_it() -> None:
    stray = TurnChangeCandidate(removed_facts=(CandidateRemoval("f1"),))

    assert merge(stray).removed_facts == ()
    assert merge(TurnChangeCandidate(), facts=stray).removed_facts == stray.removed_facts


def test_merging_keeps_the_lifetime_of_a_fact() -> None:
    fact = CandidateFact("Sie brennt.", "Die Hütte", lifetime=CandidateLifetime.SCENE)

    merged = merge(
        TurnChangeCandidate(new_entities=(HUT,)),
        TurnChangeCandidate(),
        TurnChangeCandidate(added_facts=(fact,)),
    )

    assert merged.added_facts[0].lifetime is CandidateLifetime.SCENE


def test_the_wiring_decides_how_the_parts_are_merged() -> None:
    merged = TurnChangeCandidate()

    class FixedMerge(MergeExtractionParts):
        def apply(self, request: MergeExtractionPartsRequest):
            return Success(merged)

    split = build_extract_story_turn_changes(
        ExtractionPromptSelectionResolver(FilePromptPackageCatalog(PROMPT_ROOT)),
        FixedConfigurationResolver(),
        PartExtractor(),
        parts=2,
        merge_parts=FixedMerge(),
    )

    assert split.apply(request()).data.candidate is merged


@pytest.mark.parametrize("limit", [1, 2])
def test_a_shared_pool_limits_the_calls_that_run_at_the_same_time(limit: int) -> None:
    running, most = [], []
    lock = threading.Lock()

    class Counting(PartExtractor):
        def extract(self, call):
            with lock:
                running.append(call)
                most.append(len(running))
            time.sleep(0.02)
            with lock:
                running.pop()
            return super().extract(call)

    with TurnCallPool(limit) as pool:
        result = operation(Counting(), 3).apply(replace(request(), pool=pool))

    assert isinstance(result, Success)
    assert max(most) <= limit


def _package():
    return FilePromptPackageCatalog(PROMPT_ROOT).load("story.base", "1")


def _turn_tasks(parts: tuple[ExtractionPart, ...], split: int) -> tuple[str, ...]:
    if split == 1:
        return ("worldstate_extraction",)
    return tuple(f"worldstate_extraction_{part.value}" for part in parts)


@pytest.mark.parametrize("split", [1, 2, 3])
def test_a_turn_sends_only_the_task_of_its_parts_and_the_option(split: int) -> None:
    """The exact prompts of a turn; the addition for the opening must not leak."""
    extractor = PartExtractor()

    operation(extractor, split).apply(request())

    package = _package()
    option = package.category("extraction").option("combined").description
    for call in extractor.calls:
        assert call.request.system_prompts == (
            *(package.task(t).text for t in _turn_tasks(call.request.parts, split)),
            option,
        )


@pytest.mark.parametrize("split", [1, 2, 3])
def test_the_opening_adds_its_task_to_every_call(split: int) -> None:
    extractor = PartExtractor()

    operation(extractor, split).apply(replace(request(), opening=True))

    package = _package()
    option = package.category("extraction").option("combined").description
    assert len(extractor.calls) == split
    for call in extractor.calls:
        assert call.request.system_prompts == (
            *(package.task(t).text for t in _turn_tasks(call.request.parts, split)),
            package.task("worldstate_extraction_opening").text,
            option,
        )


@pytest.mark.parametrize(
    "task_id", ["worldstate_extraction", "worldstate_extraction_facts"]
)
def test_the_prompts_that_ask_for_facts_ask_who_forgot_one(task_id: str) -> None:
    text = " ".join(_package().task(task_id).text.split())

    assert "forgotten_facts" in text and "forgotten_by" in text
    assert "nicht erwähnt, leugnet, darüber lügt" in text
    assert "Im Zweifel bleibt die Liste leer" in text
    assert "(wissen: …)" in text


def test_the_opening_prompt_says_what_differs_at_the_start() -> None:
    text = " ".join(_package().task("worldstate_extraction_opening").text.split())

    assert "Alles, was die Erzählung etabliert, ist neu" in text
    assert "Schauplatz" in text and "located_in" in text
    assert "„Ich“" in text and "„Du“" in text
    assert "von vor der Eröffnung" in text and "„dauerhaft“" in text
    assert "learned_facts und forgotten_facts bleiben leer" in text


def test_knowers_named_by_name_become_the_local_reference() -> None:
    tessa = CandidateEntity("n1", EntityKind.CHARACTER, "Tessa")
    merged = merge(
        TurnChangeCandidate(new_entities=(tessa,)),
        facts=TurnChangeCandidate(
            added_facts=(CandidateFact("Sie kann lesen.", "Tessa"),),
            knowledge=(
                CandidateKnowledge("tessa", added_fact=0),
                CandidateKnowledge("e1", fact_handle="f1"),
                CandidateKnowledge("n1", fact_handle="f1"),
            ),
            forgotten_knowledge=(CandidateKnowledge("tessa", fact_handle="f1"),),
        ),
    )

    assert [(k.knower_ref, k.added_fact) for k in merged.knowledge] == [
        ("n1", 0),
        ("e1", None),
        ("?n1", None),
    ]
    assert [(k.knower_ref, k.fact_handle) for k in merged.forgotten_knowledge] == [
        ("n1", "f1")
    ]
