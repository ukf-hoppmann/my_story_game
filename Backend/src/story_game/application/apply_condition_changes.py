"""Add and end single conditions of one entity (no model)."""

from __future__ import annotations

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

    Names compare without case and punctuation. A condition that is ended and
    named as new in the same request stays as it was.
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
        present = {comparison_key(condition.name) for condition in request.current}
        unknown = tuple(name for name in request.ended if comparison_key(name) not in present)
        ended = {comparison_key(name) for name in request.ended} - {
            comparison_key(item.name) for item in lasting
        }
        kept = [c for c in request.current if comparison_key(c.name) not in ended]
        seen = {comparison_key(condition.name) for condition in kept}
        for item in lasting:
            if comparison_key(item.name) not in seen:
                seen.add(comparison_key(item.name))
                kept.append(Condition(item.name))
        return Success(ChangedConditions(tuple(kept), momentary, unknown))


__all__ = ["ApplyConditionChanges", "ApplyConditionChangesRequest", "ChangedConditions"]
