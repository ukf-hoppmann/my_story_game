"""Find proposed items that are only a body part or gesture of someone (no model).

The whole name has to be built that way. With an owner: the name of a character
in the genitive or a possessive pronoun, at most two lower-case words and one
word of the fixed German and English list; or that word followed by "von" or
"des" and the name. Without an owner: only a plain body part, at most with an
article and a word such as "linke", or listed words joined by hyphens
("Hand-Berührung"). So a possession ("Brins Buch"), an artefact
("Auge des Drachen") and a find ("abgetrennte Hand", "Goldener Zahn") stay.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from story_game.application.contracts import Success
from story_game.application.llm import CandidateEntity, TurnChangeCandidate
from story_game.domain import EntityKind, WorldEntity, WorldState

_BODY_PARTS_DE = """
    arm arme auge augen augenbraue augenbrauen augenlid augenlider bauch bein
    beine brust daumen ellbogen ellenbogen faust fäuste ferse fersen finger
    fingernagel fingernägel fingerspitze fingerspitzen fuß füße gesicht haar
    haare hals hand handfläche handflächen handgelenk handgelenke handrücken
    haut hände hüfte hüften kehle kinn knie knöchel kopf körper lippe lippen
    mund nacken nase oberarm oberarme oberschenkel ohr ohren rücken schenkel
    schläfe schläfen schulter schultern stirn unterarm unterarme unterschenkel
    wade waden wange wangen wimper wimpern zahn zeh zehe zehen zunge zähne
"""
_GESTURES_DE = """
    atem berührung blick blicke flüstern geste grinsen griff haltung
    händedruck kuss lachen lächeln nicken seufzen stimme stirnrunzeln umarmung
"""
_BODY_PARTS_EN = """
    ankle ankles arm arms back belly body cheek cheeks chin ear ears elbow eye
    eyebrow eyebrows eyelid eyelids eyes face feet finger fingers fingertips
    fist fists foot forearm forearms forehead hair hand hands head hip hips knee
    knees leg legs lips mouth neck nose palm shoulder shoulders skin thigh
    thighs throat thumb thumbs toe toes tongue tooth teeth wrist wrists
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

_FINDS = frozenset("haar haare haut kopf körper zahn zähne fingernagel".split())
PLAIN_BODY_PARTS = frozenset(
    word.casefold()
    for word in (
        *(word for word in _BODY_PARTS_DE.split() if word not in _FINDS),
        *"cheek ear ears elbow eye eyes fingers fist hands knee leg legs lips".split(),
        *"shoulder thumb wrist".split(),
    )
)
"""Words that are a body part even without an owner; what can be found, traded
or means something else as well ("Zahn", "Griff", "palm") is left out."""
_ARTICLES = frozenset(
    "der die das den dem des ein eine einer einen einem the a an".split()
)
_PLAIN_ADJECTIVES = frozenset(
    stem + ending
    for stem in (
        "link", "recht", "beid", "frei", "offen", "geöffnet", "geballt",
        "ausgestreckt", "erhoben", "zitternd",
    )
    for ending in ("e", "er", "es", "en", "em")
) | frozenset("left right both free open clenched outstretched raised trembling".split())

_POSSESSIVE = re.compile(
    r"(?:(?:mein|dein|sein|ihr|unser|euer)(?:e|em|en|er|es)?"
    r"|unsr(?:e|em|en|er|es)|eur(?:e|em|en|er|es)"
    r"|my|your|his|her|its|our|their)",
    re.IGNORECASE,
)

_ADDITION = re.compile(r"\s*\([^()]*\)\s*$")
_HYPHEN = re.compile("[-\u2010\u2011]")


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
        entities: tuple[WorldEntity | CandidateEntity, ...] = (
            *request.world.active_entities,
            *request.candidate.new_entities,
        )
        names = [
            name
            for entity in entities
            if entity.kind is EntityKind.CHARACTER
            for name in (entity.label, *entity.aliases)
        ]
        owners, behind = _owners(names), _owners_behind(names)
        return Success(
            frozenset(
                index
                for index, item in enumerate(request.candidate.new_entities)
                if item.kind is EntityKind.ITEM
                and _is_body_part(item.label, owners, behind)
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


def _owners_behind(names: list[str]) -> re.Pattern[str]:
    """What may stand behind: "von Brin", "der Wirtin", "des Boten"."""
    forms = []
    for name in names:
        words = _ADDITION.sub("", name).split()
        if len(words) > 1 and words[0].casefold() in _ARTICLES:
            words = words[1:]
        if words:
            forms.append(re.escape(" ".join(words)))
    if not forms:
        return re.compile(r"(?!)")
    return re.compile(
        rf"\s+(?:(?:von|of)(?:\s+(?:der|dem|the))?|vom|des|der)\s+(?:{'|'.join(forms)})(?:e?s|['’])?$",
        re.IGNORECASE,
    )


def _is_body_part(
    label: str, owners: re.Pattern[str], behind: re.Pattern[str]
) -> bool:
    label = " ".join(label.rstrip(" .!").split())
    owner = owners.match(label)
    if owner is not None:
        words = _words(label[owner.end():])
        return (
            1 <= len(words) <= 3
            and _is_listed(words[-1])
            and all(word.islower() for word in words[:-1])
        )
    owner = behind.search(label)
    words = _words(label if owner is None else label[: owner.start()])
    if len(words) > 1 and words[0].casefold() in _ARTICLES:
        words = words[1:]
    if not words:
        return False
    *before, noun = (word.casefold() for word in words)
    if owner is not None:
        return (
            _is_listed(noun)
            and len(before) <= 2
            and all(word.islower() for word in words[1:-1])
        )
    return (noun in PLAIN_BODY_PARTS or _is_compound(noun)) and all(
        word in _PLAIN_ADJECTIVES for word in before
    )


def _is_listed(word: str) -> bool:
    return word.casefold() in BODY_PART_WORDS or _is_compound(word)


def _is_compound(word: str) -> bool:
    """Words of the list joined by hyphens, e.g. "Hand-Berührung"."""
    parts = _HYPHEN.split(word.casefold())
    return len(parts) > 1 and all(part in BODY_PART_WORDS for part in parts)


def _words(text: str) -> list[str]:
    return [word.rstrip(",") for word in text.split()]


__all__ = [
    "BODY_PART_WORDS",
    "PLAIN_BODY_PARTS",
    "FindBodyPartItems",
    "FindBodyPartItemsRequest",
]
