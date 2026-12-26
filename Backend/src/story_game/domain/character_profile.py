"""What is fixed about a character, described in words."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace

from .errors import InvariantCode, ValidationError

PROFILE_FIELDS = ("age", "gender", "appearance", "background", "traits", "abilities")
"""The fields of a profile in the order they are shown."""

PROFILE_FIELD_MAX_LENGTH = 300


@dataclass(frozen=True, slots=True)
class CharacterProfile:
    """Short free texts without game values; every field may be empty.

    A story turn fills an empty field once and never changes a filled one
    (``WorldState.update_entity``). Only the user changes or empties a field
    (``WorldState.edit_character``).
    """

    age: str = ""
    gender: str = ""
    appearance: str = ""
    background: str = ""
    """Role and origin."""
    traits: str = ""
    abilities: str = ""
    edited_by_user: bool = False
    """The user changed this character during the game; a rewind keeps it."""

    def __post_init__(self) -> None:
        for name in PROFILE_FIELDS:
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
        """This profile with the fields named in ``values`` set to them."""
        return replace(
            self,
            age=values.get("age", self.age),
            gender=values.get("gender", self.gender),
            appearance=values.get("appearance", self.appearance),
            background=values.get("background", self.background),
            traits=values.get("traits", self.traits),
            abilities=values.get("abilities", self.abilities),
        )

    def keeps(self, earlier: CharacterProfile) -> bool:
        """Whether nothing filled in ``earlier`` was changed or emptied."""
        return self.edited_by_user is earlier.edited_by_user and all(
            getattr(self, name) == value for name, value in earlier.filled().items()
        )


__all__ = ["PROFILE_FIELDS", "PROFILE_FIELD_MAX_LENGTH", "CharacterProfile"]
