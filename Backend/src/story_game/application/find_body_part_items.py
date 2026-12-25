"""Find proposed items that are only a body part or gesture of someone (no model).

The whole name has to be built that way: the name of a character in the
genitive or a possessive pronoun, at most two lower-case words and one word of
the fixed German and English list. So a possession ("Brins Buch") and an
artefact ("Auge des Drachen") stay.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from story_game.application.contracts import Success
from story_game.application.llm import TurnChangeCandidate
from story_game.domain import EntityKind, WorldState

_BODY_PARTS_DE = """
    arm arme auge augen augenbraue augenbrauen bauch bein beine brust ellbogen
    faust fäuste finger fingerspitzen fuß füße gesicht haar haare hals
    handfläche handgelenk hand hände hüfte kinn knie kopf körper lippen mund
    nacken nase ohr ohren rücken schulter schultern stirn wange wangen
"""
_GESTURES_DE = """
    atem berührung blick blicke flüstern geste grinsen griff haltung
    händedruck kuss lachen lächeln nicken seufzen stimme stirnrunzeln umarmung
"""
_BODY_PARTS_EN = """
    arm arms back belly body cheek cheeks chest chin ear ears elbow eye eyebrow
    eyebrows eyes face feet finger fingers fingertips fist fists foot forehead
    hair hand hands head hip hips knee knees leg legs lips mouth neck nose palm
    shoulder shoulders wrist
"""
_GESTURES_EN = """
    breath embrace frown gaze gesture glance grasp grin grip handshake hug kiss
    laugh look nod posture sigh smile touch voice whisper
"""
BODY_PART_WORDS = frozenset(
    word.casefold()
    for words in (_BODY_PARTS_DE, _GESTURES_DE, _BODY_PARTS_EN, _GESTURES_EN)
    for word in words.split()
)

_POSSESSIVE = re.compile(
    r"(?:(?:mein|dein|sein|ihr|unser|euer)(?:e|em|en|er|es)?"
    r"|unsr(?:e|em|en|er|es)|eur(?:e|em|en|er|es)"
    r"|my|your|his|her|its|our|their)",
    re.IGNORECASE,
)

_ADDITION = re.compile(r"\s*\([^()]*\)\s*$")


@dataclass(frozen=True, slots=True)
class FindBodyPartItemsRequest:
    world: WorldState
    candidate: TurnChangeCandidate


class FindBodyPartItems:
    """The positions in ``new_entities`` of the items that are no items.

    Characters are the active ones of the world and the new ones of the
    proposal, under their label and aliases.
    """

    def apply(
        self, request: FindBodyPartItemsRequest
    ) -> Success[frozenset[int]]:
        names = [
            name
            for entity in (
                *request.world.active_entities,
                *request.candidate.new_entities,
            )
            if entity.kind is EntityKind.CHARACTER
            for name in (entity.label, *entity.aliases)
        ]
        owners = _owners(names)
        return Success(
            frozenset(
                index
                for index, item in enumerate(request.candidate.new_entities)
                if item.kind is EntityKind.ITEM and _is_body_part(item.label, owners)
            )
        )


def _owners(names: list[str]) -> re.Pattern[str]:
    """What may stand in front: a name in the genitive or a possessive pronoun."""
    forms = [_POSSESSIVE.pattern]
    for name in names:
        name = _ADDITION.sub("", name).strip()
        if not name:
            continue
        ending = r"(?:['’]s?)" if name.casefold().endswith(("s", "ß", "x", "z")) else r"(?:['’]?s)"
        forms.append(re.escape(name) + ending)
    return re.compile(rf"(?:{'|'.join(forms)})(?=\s)", re.IGNORECASE)


def _is_body_part(label: str, owners: re.Pattern[str]) -> bool:
    owner = owners.match(label)
    if owner is None:
        return False
    words = [word.rstrip(",") for word in label[owner.end():].rstrip(" .!").split()]
    return (
        1 <= len(words) <= 3
        and words[-1].casefold() in BODY_PART_WORDS
        and all(word.islower() for word in words[:-1])
    )


__all__ = ["BODY_PART_WORDS", "FindBodyPartItems", "FindBodyPartItemsRequest"]
