"""The profile of a character: optional fields a turn fills once and never changes."""

from __future__ import annotations

from dataclasses import replace

import pytest

from story_game.domain import (
    PROFILE_FIELD_MAX_LENGTH,
    PROFILE_FIELDS,
    PROFILE_TEXT_FIELDS,
    ActorProfile,
    ActorRole,
    CharacterProfile,
    EditCharacter,
    EntityKind,
    Gender,
    InvalidReferenceError,
    InvariantCode,
    StorySequence,
    UpdateEntity,
    ValidationError,
    WorldEntity,
    WorldState,
)
from tests.ids import sid

BRINA = WorldEntity(
    sid("brina"),
    EntityKind.CHARACTER,
    "Brina",
    "Schreibt Briefe.",
    ActorProfile(ActorRole.NEUTRAL),
    profile=CharacterProfile(age="Mitte 30"),
)
LAMP = WorldEntity(sid("lamp"), EntityKind.ITEM, "Lampe")
WORLD = WorldState(entities=(BRINA, LAMP))


def test_every_field_is_optional_and_trimmed() -> None:
    assert CharacterProfile().filled() == {}
    assert CharacterProfile(age="  Mitte \n 30 ").age == "Mitte 30"
    assert WorldEntity(sid("x"), EntityKind.CHARACTER, "X").profile == CharacterProfile()


def test_filled_names_only_the_filled_fields_in_a_fixed_order() -> None:
    profile = CharacterProfile(abilities="schwimmt", age="40")

    assert list(profile.filled().items()) == [("age", "40"), ("abilities", "schwimmt")]
    assert PROFILE_FIELDS == (
        "age",
        "gender",
        "appearance",
        "background",
        "traits",
        "abilities",
    )


def test_a_value_that_is_too_long_is_rejected() -> None:
    CharacterProfile(traits="x" * PROFILE_FIELD_MAX_LENGTH)
    with pytest.raises(ValidationError) as caught:
        CharacterProfile(traits="x" * (PROFILE_FIELD_MAX_LENGTH + 1))
    assert caught.value.code is InvariantCode.PROFILE_FIELD_TOO_LONG


def test_filling_keeps_what_is_there() -> None:
    old = CharacterProfile(age="40", edited_by_user=True)

    filled = old.filled_from(CharacterProfile(age="20", gender=Gender.MALE))

    assert filled == CharacterProfile(age="40", gender=Gender.MALE, edited_by_user=True)


@pytest.mark.parametrize("name", PROFILE_FIELDS)
def test_with_fields_sets_each_field_and_keeps_the_rest(name: str) -> None:
    old = {field: f"alt {field}" for field in PROFILE_TEXT_FIELDS}
    before = CharacterProfile(**old, gender=Gender.MALE, edited_by_user=True)
    new = Gender.FEMALE if name == "gender" else "neu"

    changed = before.with_fields({name: new})

    assert changed == replace(before, **{name: new})


def test_only_a_character_has_a_profile() -> None:
    with pytest.raises(ValidationError) as caught:
        replace(LAMP, profile=CharacterProfile(age="alt"))
    assert caught.value.code is InvariantCode.ENTITY_PROFILE_KIND


def test_a_turn_may_fill_an_empty_field() -> None:
    entity = replace(BRINA, profile=replace(BRINA.profile, gender=Gender.FEMALE))

    world = WORLD.apply_operation(UpdateEntity(entity))

    assert world.entity(BRINA.id).profile.gender is Gender.FEMALE


@pytest.mark.parametrize(
    "profile",
    [
        CharacterProfile(age="20"),
        CharacterProfile(),
        CharacterProfile(age="Mitte 30", edited_by_user=True),
    ],
)
def test_a_turn_never_changes_a_filled_field(profile: CharacterProfile) -> None:
    with pytest.raises(ValidationError) as caught:
        WORLD.apply_operation(UpdateEntity(replace(BRINA, profile=profile)))
    assert caught.value.code is InvariantCode.ENTITY_PROFILE_CHANGE


def test_the_user_may_change_and_empty_everything() -> None:
    world = WORLD.apply_operation(
        EditCharacter(BRINA.id, "Führt die Bibliothek.", CharacterProfile(gender=Gender.FEMALE))
    )

    edited = world.entity(BRINA.id)
    assert edited.description == "Führt die Bibliothek."
    assert edited.profile == CharacterProfile(gender=Gender.FEMALE, edited_by_user=True)
    assert (edited.label, edited.actor) == (BRINA.label, BRINA.actor)


def test_the_user_edits_only_an_active_character() -> None:
    gone = replace(BRINA, inactive_at=StorySequence(2))

    with pytest.raises(ValidationError) as caught:
        WORLD.apply_operation(EditCharacter(LAMP.id, "", CharacterProfile()))
    assert caught.value.code is InvariantCode.ENTITY_PROFILE_KIND
    with pytest.raises(ValidationError) as caught:
        WorldState(entities=(gone,)).apply_operation(
            EditCharacter(gone.id, "", CharacterProfile())
        )
    assert caught.value.code is InvariantCode.INACTIVE_REFERENCED
    with pytest.raises(InvalidReferenceError):
        WORLD.apply_operation(EditCharacter(sid("nobody"), "", CharacterProfile()))


def test_only_what_the_user_edited_is_carried_to_an_older_world() -> None:
    odo = replace(BRINA, id=sid("odo"), label="Odo", profile=CharacterProfile())
    older = WorldState(entities=(BRINA, odo, LAMP))
    newer = older.apply_operation(
        EditCharacter(BRINA.id, "Neu.", CharacterProfile(age="50"))
    )
    newer = newer.apply_operation(
        UpdateEntity(replace(odo, profile=CharacterProfile(age="12")))
    ).add_entity(
        replace(
            BRINA, id=sid("late"), label="Spät", profile=CharacterProfile(edited_by_user=True)
        )
    )

    world = older.with_user_edits_of(newer)

    assert world.entity(BRINA.id) == newer.entity(BRINA.id)
    assert world.entity(odo.id) == odo
    assert [item.label for item in world.entities] == ["Brina", "Odo", "Lampe"]


STRANGER = WorldEntity(
    sid("stranger"),
    EntityKind.CHARACTER,
    "hagere Frau",
    actor=ActorProfile(ActorRole.NEUTRAL),
    aliases=("Botin",),
)
STREET = WorldState(entities=(STRANGER, LAMP))


def named(entity: WorldEntity, label: str, *aliases: str, settled: bool = True) -> UpdateEntity:
    profile = replace(entity.profile, name_settled=settled)
    return UpdateEntity(replace(entity, label=label, aliases=aliases, profile=profile))


def test_a_turn_may_give_a_character_its_name_once() -> None:
    world = STREET.apply_operation(named(STRANGER, "Marte", "hagere Frau", "Botin"))

    marte = world.entity(STRANGER.id)
    assert (marte.label, marte.aliases) == ("Marte", ("hagere Frau", "Botin"))
    with pytest.raises(ValidationError) as caught:
        world.apply_operation(named(marte, "Marta", "Marte", "hagere Frau", "Botin"))
    assert caught.value.code is InvariantCode.ENTITY_LABEL_CHANGE


@pytest.mark.parametrize(
    "operation",
    [
        named(STRANGER, "Marte", "Botin"),
        named(STRANGER, "Marte", "hagere Frau", "Botin", settled=False),
        UpdateEntity(replace(LAMP, label="Laterne", aliases=("Lampe",))),
    ],
    ids=["the old label is lost", "the name stays open", "not a character"],
)
def test_any_other_new_label_is_rejected(operation: UpdateEntity) -> None:
    with pytest.raises(ValidationError) as caught:
        STREET.apply_operation(operation)
    assert caught.value.code is InvariantCode.ENTITY_LABEL_CHANGE


def test_a_turn_never_reopens_a_settled_name() -> None:
    settled = replace(STRANGER, profile=CharacterProfile(name_settled=True))

    with pytest.raises(ValidationError) as caught:
        WorldState(entities=(settled,)).apply_operation(
            UpdateEntity(replace(settled, profile=CharacterProfile()))
        )
    assert caught.value.code is InvariantCode.ENTITY_PROFILE_CHANGE


def test_the_user_may_set_name_and_aliases_at_any_time() -> None:
    world = STREET
    for name, aliases in (
        ("Marte", ("Botin", " botin ", "", "marte", "Läuferin")),
        (" Marta  Vell ", ()),
    ):
        world = world.apply_operation(
            EditCharacter(STRANGER.id, "", CharacterProfile(), name, aliases)
        )
        if name == "Marte":
            assert world.entity(STRANGER.id).aliases == ("Botin", "Läuferin")

    edited = world.entity(STRANGER.id)
    assert (edited.label, edited.aliases) == ("Marta Vell", ())
    assert edited.profile == CharacterProfile(edited_by_user=True, name_settled=True)


def test_an_edit_without_a_name_keeps_it_and_leaves_it_open() -> None:
    world = STREET.apply_operation(
        EditCharacter(STRANGER.id, "", CharacterProfile(age="40"), aliases=("Läuferin",))
    )

    edited = world.entity(STRANGER.id)
    assert (edited.label, edited.aliases) == ("hagere Frau", ("Läuferin",))
    assert not edited.profile.name_settled
    kept = world.apply_operation(
        EditCharacter(STRANGER.id, "", CharacterProfile(), "hagere Frau")
    ).entity(STRANGER.id)
    assert kept.aliases == ("Läuferin",)
    assert not kept.profile.name_settled


def test_an_edit_keeps_a_name_settled_by_a_turn() -> None:
    world = STREET.apply_operation(named(STRANGER, "Marte", "hagere Frau", "Botin"))

    world = world.apply_operation(EditCharacter(STRANGER.id, "", CharacterProfile()))

    assert world.entity(STRANGER.id).profile.name_settled


def test_the_user_cannot_empty_a_name() -> None:
    with pytest.raises(ValidationError):
        STREET.apply_operation(EditCharacter(STRANGER.id, "", CharacterProfile(), "  "))


def test_name_and_aliases_the_user_set_are_carried_to_an_older_world() -> None:
    newer = STREET.apply_operation(
        EditCharacter(STRANGER.id, "", CharacterProfile(), "Marte", ("hagere Frau",))
    )

    world = STREET.with_user_edits_of(newer)

    assert world.entity(STRANGER.id) == newer.entity(STRANGER.id)


def test_a_name_from_a_turn_is_not_carried_to_an_older_world() -> None:
    newer = STREET.apply_operation(named(STRANGER, "Marte", "hagere Frau", "Botin"))

    assert STREET.with_user_edits_of(newer) == STREET
