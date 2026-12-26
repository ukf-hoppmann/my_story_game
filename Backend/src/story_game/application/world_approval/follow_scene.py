"""Let a figure or creature that loses its place follow the scene (no model).

The extraction often ends the old place without naming a usable new one. When
the main scene location of the same proposal is another place, that is where it
went; the step adds the missing link and the approval treats both as one move.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Mapping

from story_game.application.contracts import Success
from story_game.application.llm import CandidateLink, TurnChangeCandidate
from story_game.domain import EntityKind, EntityLink, RelationKind, StableId, WorldState


@dataclass(frozen=True, slots=True)
class FollowSceneRequest:
    world: WorldState
    candidate: TurnChangeCandidate
    entity_ids: Mapping[str, StableId]
    """Every usable reference and what it stands for, duplicates redirected."""
    link_handles: Mapping[str, StableId]


@dataclass(frozen=True, slots=True)
class FollowedScene:
    candidate: TurnChangeCandidate
    """The candidate with one ``located_in`` more per completed move."""
    followed: tuple[int, ...] = ()
    """Positions in ``removed_links`` that were completed."""
    place: str = ""
    """Name of the main scene location; model text."""


class FollowScene:
    """Complete the removed place of a being with the main scene location.

    The main scene location is the first scene entry that is a location. Nothing
    is added when it is missing or the place that was left, or when the proposal
    names a new place for the being that can be resolved.
    """

    def apply(self, request: FollowSceneRequest) -> Success[FollowedScene]:
        candidate, ids = request.candidate, request.entity_ids
        main = _main_location(request)
        if main is None:
            return Success(FollowedScene(candidate))
        reference, place = main
        beings = {
            entity.id
            for entity in request.world.active_entities
            if entity.kind in (EntityKind.CHARACTER, EntityKind.CREATURE)
        }
        links = {link.id: link for link in request.world.active_links}
        moved = {
            ids[link.source_ref]
            for link in candidate.added_links
            if link.kind is RelationKind.LOCATED_IN
            and link.source_ref in ids
            and link.target_ref in ids
        }
        references = {entity_id: name for name, entity_id in reversed(tuple(ids.items()))}
        added: list[CandidateLink] = []
        followed: list[int] = []
        for index, removal in enumerate(candidate.removed_links):
            link_id = request.link_handles.get(removal.handle)
            old = None if link_id is None else links.get(link_id)
            if old is None or not _left_by(old, beings - moved) or old.target_id == ids[reference]:
                continue
            if old.source_id not in references:
                continue
            moved.add(old.source_id)
            followed.append(index)
            added.append(
                CandidateLink(
                    references[old.source_id],
                    reference,
                    RelationKind.LOCATED_IN,
                    evidence=removal.evidence,
                )
            )
        if not added:
            return Success(FollowedScene(candidate))
        completed = replace(candidate, added_links=(*candidate.added_links, *added))
        return Success(FollowedScene(completed, tuple(followed), place))


def _left_by(link: EntityLink, beings: set[StableId]) -> bool:
    return link.kind is RelationKind.LOCATED_IN and link.source_id in beings


def _main_location(request: FollowSceneRequest) -> tuple[str, str] | None:
    """Reference and name of the first scene entry that is a location."""
    names = {
        entity.id: entity.label
        for entity in request.world.active_entities
        if entity.kind is EntityKind.LOCATION
    }
    for item in request.candidate.new_entities:
        if item.kind is EntityKind.LOCATION and item.local_ref in request.entity_ids:
            names.setdefault(request.entity_ids[item.local_ref], item.label)
    for scene_entry in request.candidate.scene:
        found = request.entity_ids.get(scene_entry.reference)
        if found is not None and found in names:
            return scene_entry.reference, names[found]
    return None


__all__ = ["FollowScene", "FollowSceneRequest", "FollowedScene"]
