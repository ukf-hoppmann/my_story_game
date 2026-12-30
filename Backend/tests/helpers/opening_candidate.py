"""The turn candidate an extraction of an opening yields against an empty world."""

from __future__ import annotations

from story_game.application.llm import (
    CandidateEntity,
    CandidateFact,
    CandidateLink,
    CandidateSceneReference,
    TurnChangeCandidate,
)


def opening_candidate(
    entities: tuple[CandidateEntity, ...] = (),
    links: tuple[CandidateLink, ...] = (),
    facts: tuple[CandidateFact, ...] = (),
    scene_refs: tuple[str, ...] = (),
) -> TurnChangeCandidate:
    return TurnChangeCandidate(
        new_entities=entities,
        added_links=links,
        added_facts=facts,
        scene=tuple(CandidateSceneReference(ref) for ref in scene_refs),
    )
