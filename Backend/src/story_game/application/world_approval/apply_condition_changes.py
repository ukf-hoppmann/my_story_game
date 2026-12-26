"""Add and end single conditions of one entity (no model)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from story_game.application.comparison_key import comparison_key
from story_game.application.contracts import Success
from story_game.application.llm import CandidateCondition, CandidateLifetime
from story_game.domain import Condition


@dataclass(frozen=True, slots=True)
class ApplyConditionChangesRequest:
    current: tuple[Condition, ...]
    new: tuple[CandidateCondition, ...] = ()
    ended: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ChangedConditions:
    conditions: tuple[Condition, ...]
    momentary: tuple[str, ...] = ()
    """Names of new conditions that are not stored."""
    unknown: tuple[str, ...] = ()
    """Names of ended conditions the entity does not have."""


class ApplyConditionChanges:
    """Keep every condition that is not ended; add new lasting ones once.

    Names compare without case and punctuation. An addition in parentheses at
    the end only makes a difference when both names have one: "Griff" and
    "Griff (fest)" are one condition. Ending prefers the exactly equal name. A
    condition that is ended and named as new in the same request stays as it was.
    """

    def apply(
        self, request: ApplyConditionChangesRequest
    ) -> Success[ChangedConditions]:
        momentary = tuple(
            item.name
            for item in request.new
            if item.lifetime is CandidateLifetime.MOMENTARY
        )
        lasting = tuple(
            item
            for item in request.new
            if item.lifetime is not CandidateLifetime.MOMENTARY
        )
        kept = list(request.current)
        unknown: list[str] = []
        for name in request.ended:
            found = _named(request.current, name)
            if not found:
                unknown.append(name)
            elif not any(_same(name, item.name) for item in lasting):
                kept = [condition for condition in kept if condition not in found]
        for item in lasting:
            if not any(_same(item.name, condition.name) for condition in kept):
                kept.append(Condition(item.name))
        return Success(ChangedConditions(tuple(kept), momentary, tuple(unknown)))


_ADDITION = re.compile(r"\s*\([^()]*\)\s*$")


def _same(first: str, second: str) -> bool:
    """Equal names, or equal but for an addition only one of them has."""
    if comparison_key(first) == comparison_key(second):
        return True
    bare = _without_addition(first), _without_addition(second)
    return (bare[0] != first) != (bare[1] != second) and comparison_key(
        bare[0]
    ) == comparison_key(bare[1])


def _without_addition(name: str) -> str:
    return _ADDITION.sub("", name) or name


def _named(conditions: tuple[Condition, ...], name: str) -> list[Condition]:
    """The conditions ``name`` stands for; an exactly equal one comes first."""
    key = comparison_key(name)
    exact = [item for item in conditions if comparison_key(item.name) == key]
    return exact or [item for item in conditions if _same(item.name, name)]


__all__ = ["ApplyConditionChanges", "ApplyConditionChangesRequest", "ChangedConditions"]
