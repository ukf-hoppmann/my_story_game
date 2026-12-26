"""What is fixed about a character: its gender and short texts."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from enum import StrEnum

from .errors import InvariantCode, ValidationError

PROFILE_FIELDS = ("age", "gender", "appearance", "background", "traits", "abilities")
"""The fields of a profile in the order they are shown."""

PROFILE_TEXT_FIELDS = tuple(name for name in PROFILE_FIELDS if name != "gender")
"""The fields that hold a free text; the gender is a choice."""

PROFILE_FIELD_MAX_LENGTH = 300

CHARACTER_NAME_MAX_LENGTH = 100
"""For a name a turn or the user gives; older labels may be longer."""


class Gender(StrEnum):
    MALE = "male"
    FEMALE = "female"
    DIVERSE = "diverse"


@dataclass(frozen=True, slots=True)
class CharacterProfile:
    """The gender and short free texts without game values; every field may be
    empty.

    A story turn fills an empty field once and never changes a filled one
    (``WorldState.update_entity``). Only the user changes or empties a field
    (``WorldState.edit_character``).
    """

    age: str = ""
    gender: Gender | None = None
    appearance: str = ""
    background: str = ""
    """Occupation and origin, not the role in the game."""
    traits: str = ""
    """Lasting character traits, not a mood."""
    abilities: str = ""
    edited_by_user: bool = False
    """The user changed this character during the game; a rewind keeps it."""
    name_settled: bool = False
    """The label of the character is its settled name: the user set it or a turn
    gave it once. No turn changes it again."""

    def __post_init__(self) -> None:
        for name in PROFILE_TEXT_FIELDS:
            value = " ".join(getattr(self, name).split())
            if len(value) > PROFILE_FIELD_MAX_LENGTH:
                raise ValidationError(
                    "Eine Angabe im Steckbrief ist zu lang "
                    f"(höchstens {PROFILE_FIELD_MAX_LENGTH} Zeichen)",
                    code=InvariantCode.PROFILE_FIELD_TOO_LONG,
                )
            object.__setattr__(self, name, value)

    def filled(self) -> dict[str, str]:
        """The filled fields by name, in the order of ``PROFILE_FIELDS``."""
        return {name: getattr(self, name) for name in PROFILE_FIELDS if getattr(self, name)}

    def filled_from(self, other: CharacterProfile) -> CharacterProfile:
        """This profile with its empty fields taken from ``other``."""
        return self.with_fields(other.filled() | self.filled())

    def with_fields(self, values: Mapping[str, str]) -> CharacterProfile:
        """This profile with the fields named in ``values`` set to them.

        The value of ``gender`` is the value of a ``Gender``.
        """
        gender = values.get("gender")
        return replace(
            self,
            age=values.get("age", self.age),
            gender=self.gender if gender is None else Gender(gender),
            appearance=values.get("appearance", self.appearance),
            background=values.get("background", self.background),
            traits=values.get("traits", self.traits),
            abilities=values.get("abilities", self.abilities),
        )

    def keeps(self, earlier: CharacterProfile) -> bool:
        """Whether nothing filled in ``earlier`` was changed or emptied and a
        settled name stayed settled."""
        return (
            self.edited_by_user is earlier.edited_by_user
            and (self.name_settled or not earlier.name_settled)
            and all(
                getattr(self, name) == value for name, value in earlier.filled().items()
            )
        )


__all__ = [
    "CHARACTER_NAME_MAX_LENGTH",
    "PROFILE_FIELDS",
    "PROFILE_FIELD_MAX_LENGTH",
    "PROFILE_TEXT_FIELDS",
    "CharacterProfile",
    "Gender",
]
