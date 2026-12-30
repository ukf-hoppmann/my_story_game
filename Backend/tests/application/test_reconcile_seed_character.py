from __future__ import annotations

from dataclasses import replace

import pytest

from story_game.application import Success
from story_game.application.initialization_models import ControllableCharacterSeed
from story_game.application.reconcile_seed_character import (
    ReconcileSeedCharacter,
    ReconcileSeedCharacterRequest,
)
from story_game.domain import (
    ActorProfile,
    ActorRole,
    CharacterProfile,
    EntityKind,
    EntityLink,
    Fact,
    KnowledgeEntry,
    GameConfiguration,
    Gender,
    PromptProfile,
    RelationKind,
    StableId,
    StorySequence,
    WorldEntity,
    WorldState,
)
from tests.ids import sid


def configuration(
    perspective: str = "first_person", control_mode: str = "player"
) -> GameConfiguration:
    return GameConfiguration(
        "de",
        PromptProfile(
            genre="fantasy",
            tone="balanced",
            prose_style="balanced",
            perspective=perspective,
            pacing="balanced",
            control_mode=control_mode,
            player_agency="strict",
            consequence="balanced",
            challenge="balanced",
            content_profile="teen",
        ),
        (),
        "story.base",
        "1",
    )


def character(label: str, description: str = "", aliases: tuple[str, ...] = ()) -> WorldEntity:
    return WorldEntity(
        id=StableId.new(),
        kind=EntityKind.CHARACTER,
        label=label,
        description=description,
        actor=ActorProfile(ActorRole.NEUTRAL),
        aliases=aliases,
    )


def reconcile(world: WorldState, seeds, **kwargs) -> WorldState:
    result = ReconcileSeedCharacter().apply(
        ReconcileSeedCharacterRequest(configuration(**kwargs), world, tuple(seeds))
    )
    assert isinstance(result, Success)
    return result.data


def test_narrator_pronoun_is_merged_into_the_seed_keeping_links() -> None:
    narrator = character("Ich", "Der Erzähler/Beobachter der Szene.")
    tavern = WorldEntity(StableId.new(), EntityKind.LOCATION, "Taverne")
    link = EntityLink(StableId.new(), narrator.id, tavern.id, RelationKind.LOCATED_IN)
    world = WorldState(entities=(narrator, tavern), links=(link,), scene_location_ids=(tavern.id,))

    result = reconcile(world, [ControllableCharacterSeed("Maren", "Eine Söldnerin.")])

    merged = next(e for e in result.entities if e.id == narrator.id)
    assert merged.label == "Maren"
    assert merged.description == "Eine Söldnerin."
    assert merged.aliases == ("Ich",)
    assert merged.actor == ActorProfile(ActorRole.NEUTRAL)
    assert len(result.entities) == 2
    assert result.links == (link,)
    assert result.scene_location_ids == (tavern.id,)


def test_blank_seed_description_keeps_the_extracted_description() -> None:
    narrator = character("Du", "Eine Reisende.")

    result = reconcile(
        WorldState(entities=(narrator,)),
        [ControllableCharacterSeed("Maren")],
        perspective="second_person",
    )

    assert result.entities[0].label == "Maren"
    assert result.entities[0].description == "Eine Reisende."
    assert result.entities[0].aliases == ("Du",)


def test_existing_character_with_the_seed_name_is_kept() -> None:
    maren = character("maren", "Alt.")
    other = character("Gorm")

    result = reconcile(
        WorldState(entities=(maren, other)),
        [ControllableCharacterSeed("Maren", "Neu.")],
    )

    assert [e.id for e in result.entities] == [maren.id, other.id]
    assert result.entities[0].description == "Neu."
    assert result.entities[0].label == "maren"


def test_alias_match_counts_as_name_match() -> None:
    maren = character("Die Söldnerin", aliases=("Maren",))

    result = reconcile(WorldState(entities=(maren,)), [ControllableCharacterSeed("Maren")])

    assert [e.id for e in result.entities] == [maren.id]


def test_seed_becomes_new_neutral_character_without_a_match() -> None:
    gorm = character("Gorm")

    result = reconcile(
        WorldState(entities=(gorm,)), [ControllableCharacterSeed("Maren", "Neu.")]
    )

    assert len(result.entities) == 2
    created = result.entities[1]
    assert (created.label, created.description, created.kind) == (
        "Maren",
        "Neu.",
        EntityKind.CHARACTER,
    )
    assert created.actor == ActorProfile(ActorRole.NEUTRAL)
    assert created.id != gorm.id


def test_empty_world_gets_the_seed_character() -> None:
    result = reconcile(WorldState(), [ControllableCharacterSeed("Maren")])

    assert [e.label for e in result.entities] == ["Maren"]


def test_narrator_pronoun_is_not_merged_in_third_person() -> None:
    narrator = character("Ich")

    result = reconcile(
        WorldState(entities=(narrator,)),
        [ControllableCharacterSeed("Maren")],
        perspective="third_person_limited",
    )

    assert [e.label for e in result.entities] == ["Ich", "Maren"]


@pytest.mark.parametrize(
    ("kwargs", "seeds"),
    [
        ({"perspective": "third_person_limited", "control_mode": "director"},
         [ControllableCharacterSeed("Maren")]),
        ({}, []),
        ({}, [ControllableCharacterSeed("Maren"), ControllableCharacterSeed("Gorm")]),
    ],
)
def test_world_is_unchanged_when_reconciliation_does_not_apply(kwargs, seeds) -> None:
    world = WorldState(entities=(character("Ich"),))

    assert reconcile(world, seeds, **kwargs) is world


@pytest.mark.parametrize("found", ["Maren", "Ich"])
def test_a_filled_seed_field_wins_and_an_empty_one_keeps_the_extracted_text(found) -> None:
    extracted = replace(
        character(found), profile=CharacterProfile(age="20", gender=Gender.FEMALE)
    )
    seed = ControllableCharacterSeed(
        "Maren", profile=CharacterProfile(age="Mitte 30", traits="stur")
    )

    result = reconcile(WorldState(entities=(extracted,)), [seed])

    assert result.entities[0].profile == CharacterProfile(
        age="Mitte 30", gender=Gender.FEMALE, traits="stur", name_settled=True
    )


def test_a_seed_without_a_match_brings_its_profile() -> None:
    profile = CharacterProfile(age="Mitte 30")

    result = reconcile(WorldState(), [ControllableCharacterSeed("Maren", profile=profile)])

    assert result.entities[0].profile == replace(profile, name_settled=True)


def test_a_name_that_is_only_an_alias_does_not_settle_the_label() -> None:
    maren = character("Die Söldnerin", aliases=("Maren",))

    result = reconcile(WorldState(entities=(maren,)), [ControllableCharacterSeed("Maren")])

    assert not result.entities[0].profile.name_settled


@pytest.mark.parametrize("label", ["Maren", "Ich"])
def test_reconciliation_keeps_the_knowledge_of_the_character(label: str) -> None:
    narrator = character(label)
    entry = KnowledgeEntry(narrator.id, sid("f"), StorySequence(1))
    world = WorldState(
        entities=(narrator,),
        facts=(Fact(sid("f"), "Die Brücke ist weg."),),
        knowledge=(entry,),
    )

    result = reconcile(world, (ControllableCharacterSeed("Maren", ""),))

    (entity,) = result.entities
    assert entity.label == "Maren"
    assert result.knowledge == (entry,)
