"""Decide which name of a proposal an existing character gets.

A character often enters the story under a description ("the thin woman") and
says its name later. This step only decides what a proposed name is worth: the
one new label of a character, one more alias, or nothing.
``ApproveWorldChanges`` acts on the answer in its later steps. No model is involved and nothing is
written.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Mapping

from story_game.application.contracts import Success
from story_game.application.diagnostics import CleanCause
from story_game.application.world_approval.fill_character_profile import (
    names_the_game_role,
    says_nothing,
)
from story_game.application.llm import CandidateEntityUpdate, TurnChangeCandidate
from story_game.application.world_approval.redirect_duplicate_entities import name_key, same_kind
from story_game.application.world_approval.report_cleaned_items import CleanedItem
from story_game.application.resolve_mentioned_entities import without_leading_article
from story_game.domain import (
    CHARACTER_NAME_MAX_LENGTH,
    EntityKind,
    StableId,
    WorldEntity,
    WorldState,
)


@dataclass(frozen=True, slots=True)
class NameCharactersRequest:
    world: WorldState
    candidate: TurnChangeCandidate
    handles: Mapping[str, StableId]
    """The entity behind every handle of this call."""


@dataclass(frozen=True, slots=True)
class NamedCharacters:
    candidate: TurnChangeCandidate
    """The candidate; a name that cannot be the label stands in ``aliases``."""
    labels: Mapping[StableId, str]
    """The new label per character that gets its name."""
    cleaned: tuple[CleanedItem, ...] = ()


class NameCharacters:
    """The first proper name of a character becomes its label, others an alias.

    A name the character already has changes nothing. A pronoun, a placeholder,
    the role in the game, a description (it starts with an article or in lower
    case) and a text that is too long are no names. A name that belongs to
    another active being, or that the proposal gives to two of them, is not
    used either, because it would make them look like one. Once the name of a
    character is settled, and for a creature, a further name is only an alias.
    """

    def apply(self, request: NameCharactersRequest) -> Success[NamedCharacters]:
        beings = {
            entity.id: entity
            for entity in request.world.active_entities
            if same_kind(entity.kind, EntityKind.CHARACTER)
        }
        updates = [
            (_being(beings, request.handles, item.handle), _shown(item.new_name), item)
            for item in request.candidate.entity_updates
        ]
        owners: dict[str, set[StableId]] = {}
        for other in beings.values():
            for name in (other.label, *other.aliases):
                owners.setdefault(_key(name), set()).add(other.id)
        for being, name, _ in updates:
            if being is not None and name:
                owners.setdefault(_key(name), set()).add(being.id)

        labels: dict[StableId, str] = {}
        cleaned: list[CleanedItem] = []
        kept: list[CandidateEntityUpdate] = []
        for index, (being, name, item) in enumerate(updates):
            item = replace(item, new_name="")
            if name and (being is None or not _has(being, name)):
                if (
                    being is None
                    or not _is_proper_name(name)
                    or owners[_key(name)] != {being.id}
                ):
                    cleaned.append(
                        CleanedItem(
                            ("entity_updates", index), CleanCause.UNUSABLE_NAME, (name,)
                        )
                    )
                elif _may_be_named(being) and being.id not in labels:
                    labels[being.id] = name
                elif _key(name) != _key(labels.get(being.id, "")):
                    aliases = dict.fromkeys((*(item.aliases or ()), name))
                    item = replace(item, aliases=tuple(aliases))
            kept.append(item)
        candidate = replace(request.candidate, entity_updates=tuple(kept))
        return Success(NamedCharacters(candidate, labels, tuple(cleaned)))


def _being(
    beings: Mapping[StableId, WorldEntity],
    handles: Mapping[str, StableId],
    handle: str,
) -> WorldEntity | None:
    entity_id = handles.get(handle)
    return None if entity_id is None else beings.get(entity_id)


def _shown(name: str) -> str:
    return " ".join(name.split())


def _key(name: str) -> str:
    return name_key(EntityKind.CHARACTER, name)


def _has(being: WorldEntity, name: str) -> bool:
    return _key(name) in {_key(known) for known in (being.label, *being.aliases)}


def _may_be_named(being: WorldEntity) -> bool:
    return being.kind is EntityKind.CHARACTER and not being.profile.name_settled


_PRONOUNS = frozenset(
    "ich du er sie es wir ihr mich dich ihn uns euch mir dir ihm ihnen man"
    " i you he she it we they me him her us them".split()
)

_ENGLISH_ARTICLES = ("the ", "a ")


def _is_proper_name(name: str) -> bool:
    folded = name.casefold()
    return (
        name[0].isalnum()
        and not name[0].islower()
        and len(name) <= CHARACTER_NAME_MAX_LENGTH
        and folded not in _PRONOUNS
        and not folded.startswith(_ENGLISH_ARTICLES)
        and without_leading_article(name) == name
        and not says_nothing(name)
        and not names_the_game_role(name)
    )


__all__ = ["NameCharacters", "NameCharactersRequest", "NamedCharacters"]
