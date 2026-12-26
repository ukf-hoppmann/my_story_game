"""Render a character's profile for a model."""

from __future__ import annotations

from story_game.domain import CharacterProfile, Gender

_LABELS = {
    "age": "Alter",
    "gender": "Geschlecht",
    "appearance": "Aussehen",
    "background": "Hintergrund",
    "traits": "Charakterzüge",
    "abilities": "Fähigkeiten",
}

_GENDERS = {
    Gender.MALE: "männlich",
    Gender.FEMALE: "weiblich",
    Gender.DIVERSE: "divers",
}


def gender_text(gender: Gender | None) -> str:
    """The word every prompt uses for a gender; empty when it is not known."""
    return "" if gender is None else _GENDERS[gender]


def profile_text(profile: CharacterProfile) -> str:
    """The filled fields as ``Steckbrief: Alter: …; …``; empty without any."""
    texts = profile.filled()
    if not texts:
        return ""
    if profile.gender is not None:
        texts["gender"] = gender_text(profile.gender)
    return "Steckbrief: " + "; ".join(
        f"{_LABELS[name]}: {text}" for name, text in texts.items()
    )


__all__ = ["gender_text", "profile_text"]
