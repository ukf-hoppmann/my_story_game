"""Fill the empty fields of a character's profile from a proposal (no model)."""

from __future__ import annotations

import re
from dataclasses import dataclass, replace

from story_game.application.comparison_key import comparison_key
from story_game.application.contracts import Success
from story_game.application.llm import CandidateProfile
from story_game.application.profile_text import gender_text
from story_game.domain import (
    PROFILE_FIELD_MAX_LENGTH,
    PROFILE_TEXT_FIELDS,
    CharacterProfile,
    Gender,
)


@dataclass(frozen=True, slots=True)
class FillCharacterProfileRequest:
    current: CharacterProfile
    proposed: CandidateProfile


@dataclass(frozen=True, slots=True)
class FilledProfile:
    profile: CharacterProfile
    unusable: tuple[str, ...] = ()
    """Placeholders, the role in the game as background, and texts that are too
    long; the field stays empty."""
    already_filled: tuple[str, ...] = ()
    """Texts for a field that already says something else."""


class FillCharacterProfile:
    """Take every usable text for an empty field; a filled one stays.

    A text that only says that nothing is known ("unbekannt", "Alter nicht
    genannt") counts as none: stored, it would block the field for good. So
    does a background that only names the role in the game ("player").
    """

    def apply(self, request: FillCharacterProfileRequest) -> Success[FilledProfile]:
        new: dict[str, str | Gender | None] = {}
        unusable: list[str] = []
        already_filled: list[str] = []
        for name in PROFILE_TEXT_FIELDS:
            text = " ".join(getattr(request.proposed, name).split())
            current = getattr(request.current, name)
            if not text:
                continue
            if (
                says_nothing(text)
                or len(text) > PROFILE_FIELD_MAX_LENGTH
                or (name == "background" and names_the_game_role(text))
            ):
                unusable.append(text)
            elif not current:
                new[name] = text
            elif comparison_key(text) != comparison_key(current):
                already_filled.append(text)
        gender = request.proposed.gender
        if request.current.gender is None:
            new["gender"] = gender
        elif gender is not None and gender is not request.current.gender:
            already_filled.append(gender_text(gender))
        return Success(
            FilledProfile(
                replace(request.current, **new), tuple(unusable), tuple(already_filled)
            )
        )


_ADDITION = re.compile(r"\s*\([^()]*\)\s*$")

_PLACEHOLDER = re.compile(
    r"(?:(?:name|alter|geschlecht|aussehen|rolle|beruf|herkunft|hintergrund|eigenschaften|charakter"
    r"|charakterzüge|fähigkeiten) )?(?:(?:ist|sind|wird|werden) )?"
    r"(?:unbekannt|unklar|unbestimmt|undefiniert|leer|offen"
    r"|(?:noch )?nicht (?:näher )?(?:bekannt|genannt|angegeben|erwähnt|beschrieben"
    r"|bestimmt|festgelegt|definiert|spezifiziert)"
    r"|keine?|keine (?:angaben?|informationen?|besonderen|nennung|erwähnung)"
    r"|null|none|nil|n a|na|unknown|unspecified|undefined"
    r"|not (?:known|mentioned|specified|stated|given))"
)


def says_nothing(text: str) -> bool:
    """Whether a text only says that something is not known."""
    key = comparison_key(_ADDITION.sub("", text) or text)
    return not any(char.isalnum() for char in key) or bool(_PLACEHOLDER.fullmatch(key))


_GAME_ROLE = re.compile(
    r"(?:(?:rolle|role) )?(?:(?:ist|is) )?(?:(?:der|die|eine?|the|an?) )?"
    r"(?:player(?: character)?|npc|nsc|neutral"
    r"|(?:nicht ?)?spieler(?: ?(?:figur|charakter)|in)?)"
)


def names_the_game_role(text: str) -> bool:
    """Whether a text only says who plays the character."""
    return bool(_GAME_ROLE.fullmatch(comparison_key(text)))


__all__ = [
    "FillCharacterProfile",
    "FillCharacterProfileRequest",
    "FilledProfile",
    "names_the_game_role",
    "says_nothing",
]
