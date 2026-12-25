"""Find the new items that are only a body part.

"linke Hand", "Marens Hand" or "Hand von Maren" is no item of its own. A label
counts only when its head noun is a word of the list and nothing else stands
there but adjectives, articles and the name of a character or creature;
"Handschuh", "Hand aus Stein" or the eye of a dragon nobody entered stay. The
list is German. No model is involved and nothing is written.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from story_game.application.contracts import Success
from story_game.application.llm import CandidateEntity, TurnChangeCandidate
from story_game.domain import EntityKind, WorldEntity, WorldState

BODY_PART_WORDS = frozenset(
    word.casefold()
    for word in """
    Arm Arme Auge Augen Augenbraue Augenbrauen Augenlid Augenlider Bauch Bäuche
    Bein Beine Brust Brüste Daumen Ellbogen Ellenbogen Faust Fäuste Ferse Fersen
    Finger Fingernagel Fingernägel Fingerspitze Fingerspitzen Fuß Füße Gesicht
    Gesichter Haar Haare Hals Hälse Hand Hände Handfläche Handflächen Handgelenk
    Handgelenke Handrücken Haut Hüfte Hüften Kehle Kehlen Kinn Kinne Knie
    Knöchel Kopf Köpfe Lippe Lippen Mund Münder Nacken Nase Nasen Oberarm
    Oberarme Oberschenkel Ohr Ohren Rücken Schenkel Schläfe Schläfen Schulter
    Schultern Stirn Stirnen Unterarm Unterarme Unterschenkel Wade Waden Wange
    Wangen Wimper Wimpern Zahn Zähne Zeh Zehe Zehen Zunge Zungen
    """.split()
)
"""German body parts, singular and plural."""


@dataclass(frozen=True, slots=True)
class FindBodyPartItemsRequest:
    world: WorldState
    candidate: TurnChangeCandidate
    skipped: frozenset[int] = frozenset()
    """Positions in ``new_entities`` that are not created anyway."""


class FindBodyPartItems:
    """Name the positions in ``new_entities`` that are a body part and no item."""

    def apply(self, request: FindBodyPartItemsRequest) -> Success[frozenset[int]]:
        names = _names(request.world, request.candidate)
        return Success(
            frozenset(
                index
                for index, item in enumerate(request.candidate.new_entities)
                if index not in request.skipped
                and item.kind is EntityKind.ITEM
                and _is_body_part(item.label, names)
            )
        )


_BEINGS = (EntityKind.CHARACTER, EntityKind.CREATURE)
_WORD = re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*['’]?")
_ADDITION = re.compile(r"\s*\([^()]*\)\s*$")
_DETERMINERS = frozenset(
    "der die das den dem des ein eine einer einem einen eines sein seine seiner "
    "ihr ihre ihrer mein meine dein deine".split()
)
_ADJECTIVE_ENDINGS = ("er", "es", "en", "em", "e")
_GENITIVE_ENDINGS = ("", "s", "es", "n", "en", "ns", "ens", "'", "’", "'s", "’s")


def _names(world: WorldState, candidate: TurnChangeCandidate) -> tuple[tuple[str, ...], ...]:
    """Labels and aliases of all beings as word lists, without a leading article."""
    beings: list[WorldEntity | CandidateEntity] = [
        *world.active_entities,
        *candidate.new_entities,
    ]
    names: list[tuple[str, ...]] = []
    for being in beings:
        if being.kind not in _BEINGS:
            continue
        for name in (being.label, *being.aliases):
            words = _ADDITION.sub("", name).split()
            while words and words[0].casefold() in _DETERMINERS:
                words = words[1:]
            if words:
                names.append(tuple(words))
    return tuple(names)


def _is_body_part(label: str, names: tuple[tuple[str, ...], ...]) -> bool:
    words = [word.rstrip(",") for word in label.split()]
    if not all(_WORD.fullmatch(word) for word in words):
        return False
    return any(
        word.casefold() in BODY_PART_WORDS
        and _attributes(words[:position], names)
        and _owner(words[position + 1 :], names)
        for position, word in enumerate(words)
    )


def _attributes(words: list[str], names: tuple[tuple[str, ...], ...]) -> bool:
    """Whether only articles, adjectives and names stand before the head noun."""
    position = 0
    while position < len(words):
        length = _name_at(words, position, names)
        if length:
            position += length
        elif _is_filler(words[position], first=position == 0):
            position += 1
        else:
            return False
    return True


def _owner(words: list[str], names: tuple[tuple[str, ...], ...]) -> bool:
    """Whether nothing follows the head noun but whose it is."""
    if not words:
        return True
    if words[0].casefold() not in ("von", "vom", "des", "der"):
        return False
    rest = words[1:]
    while rest:
        if _name_at(rest, 0, names) == len(rest):
            return True
        if not _is_filler(rest[0], first=False):
            return False
        rest = rest[1:]
    return False


def _is_filler(word: str, *, first: bool) -> bool:
    """An article or adjective; a capital one only at the very start."""
    if word.casefold() in _DETERMINERS or word[0].islower():
        return True
    return first and word.casefold().endswith(_ADJECTIVE_ENDINGS)


def _name_at(
    words: list[str], start: int, names: tuple[tuple[str, ...], ...]
) -> int:
    """Length of the longest name standing at ``start``, also in the genitive."""
    found = 0
    for name in names:
        part = words[start : start + len(name)]
        if len(part) == len(name) and len(name) > found and _matches(part, name):
            found = len(name)
    return found


def _matches(words: list[str], name: tuple[str, ...]) -> bool:
    *head, last = [word.casefold() for word in name]
    *before, final = [word.casefold() for word in words]
    return before == head and any(final == last + ending for ending in _GENITIVE_ENDINGS)


__all__ = ["BODY_PART_WORDS", "FindBodyPartItems", "FindBodyPartItemsRequest"]
