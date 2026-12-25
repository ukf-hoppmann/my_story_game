from __future__ import annotations

import pytest

from story_game.application.apply_condition_changes import (
    ApplyConditionChanges,
    ApplyConditionChangesRequest,
)
from story_game.application.llm import CandidateCondition, CandidateLifetime
from story_game.domain import Condition


def apply(current=(), new=(), ended=()):
    return ApplyConditionChanges().apply(
        ApplyConditionChangesRequest(tuple(current), tuple(new), tuple(ended))
    ).data


def lasting(name: str) -> CandidateCondition:
    return CandidateCondition(name)


def momentary(name: str) -> CandidateCondition:
    return CandidateCondition(name, CandidateLifetime.MOMENTARY)


def names(result) -> list[str]:
    return [condition.name for condition in result.conditions]


BROKEN_ARM = Condition("gebrochener Arm", "seit dem Sturz")


def test_a_new_lasting_condition_is_added_after_the_existing_ones() -> None:
    result = apply([BROKEN_ARM], new=[lasting("gefesselt")])

    assert names(result) == ["gebrochener Arm", "gefesselt"]
    assert result.conditions[0] == BROKEN_ARM
    assert (result.momentary, result.unknown) == ((), ())


def test_a_condition_nothing_names_stays() -> None:
    assert apply([BROKEN_ARM]).conditions == (BROKEN_ARM,)


def test_only_the_ended_condition_goes() -> None:
    result = apply([BROKEN_ARM, Condition("gefesselt")], ended=["gefesselt"])

    assert result.conditions == (BROKEN_ARM,)


@pytest.mark.parametrize("name", ["Gebrochener Arm", "gebrochener Arm.", "„gebrochener  Arm“"])
def test_names_compare_without_case_and_punctuation(name: str) -> None:
    assert apply([BROKEN_ARM], new=[lasting(name)]).conditions == (BROKEN_ARM,)
    assert apply([BROKEN_ARM], ended=[name]).conditions == ()


def test_the_same_new_condition_twice_is_added_once() -> None:
    result = apply(new=[lasting("gefesselt"), lasting("Gefesselt!")])

    assert names(result) == ["gefesselt"]


def test_a_momentary_condition_is_left_out_and_named() -> None:
    result = apply([BROKEN_ARM], new=[momentary("lächelt"), lasting("gefesselt")])

    assert names(result) == ["gebrochener Arm", "gefesselt"]
    assert result.momentary == ("lächelt",)


def test_ending_an_unknown_condition_changes_nothing_and_is_named() -> None:
    result = apply([BROKEN_ARM], ended=["vergiftet"])

    assert result.conditions == (BROKEN_ARM,)
    assert result.unknown == ("vergiftet",)


def test_ending_and_naming_the_same_condition_keeps_it() -> None:
    result = apply([BROKEN_ARM], new=[lasting("Gebrochener Arm")], ended=["gebrochener Arm"])

    assert result.conditions == (BROKEN_ARM,)
