from __future__ import annotations

from dataclasses import replace

from story_game.application import Success
from story_game.application.llm import SummarizedTurn
from story_game.application.scene_image import (
    SelectSceneImageWorldRequest,
)
from story_game.domain import (
    ActorProfile,
    ActorRole,
    CharacterProfile,
    Condition,
    EntityKind,
    EntityLink,
    Gender,
    RelationKind,
    WorldEntity,
    WorldState,
)
from tests.ids import sid
from story_game.application.scene_image.select_scene_image_world import build_select_scene_image_world

MAREN = sid("maren")
ALMA = sid("alma")
BERTRAM = sid("bertram")
WOLF = sid("wolf")
TAVERN = sid("tavern")
SWORD = sid("sword")
SHIRT = sid("shirt")
GUILD = sid("guild")


def world(**changes) -> WorldState:
    values = dict(
        entities=(
            WorldEntity(
                MAREN,
                EntityKind.CHARACTER,
                "Maren",
                description="28 Jahre alt, dunkle Locken, grüne Augen.",
                actor=ActorProfile(ActorRole.PLAYER),
                conditions=(Condition("verletzt", "Schnitt am linken Arm"),),
            ),
            WorldEntity(
                ALMA,
                EntityKind.CHARACTER,
                "Alma",
                description="Alte Kartografin mit grauem Zopf.",
                aliases=("die Kartografin",),
                actor=ActorProfile(ActorRole.NEUTRAL),
            ),
            WorldEntity(
                BERTRAM,
                EntityKind.CHARACTER,
                "Bertram",
                aliases=("der Wirt",),
                actor=ActorProfile(ActorRole.NEUTRAL),
            ),
            WorldEntity(
                WOLF, EntityKind.CREATURE, "Grauwolf", description="Riesiger Wolf mit Narbe."
            ),
            WorldEntity(
                TAVERN,
                EntityKind.LOCATION,
                "Wirtshaus",
                description="Niedrige Stube, Kaminfeuer, Holzbalken.",
            ),
            WorldEntity(
                SWORD, EntityKind.ITEM, "Silberschwert", description="Schlanke Klinge, Silbergriff."
            ),
            WorldEntity(SHIRT, EntityKind.ITEM, "Leinenhemd", description="Helles Hemd."),
            WorldEntity(GUILD, EntityKind.FACTION, "Kartografengilde", description="Eine Gilde."),
        ),
        links=(
            EntityLink(sid("l1"), MAREN, SWORD, RelationKind.POSSESSES),
            EntityLink(sid("l2"), MAREN, SHIRT, RelationKind.POSSESSES),
            EntityLink(sid("l3"), ALMA, GUILD, RelationKind.MEMBER_OF),
        ),
        scene_location_ids=(TAVERN,),
    )
    values.update(changes)
    return WorldState(**values)


def turn(player_input: str, narration: str) -> SummarizedTurn:
    return SummarizedTurn(player_input, narration)


def select(state: WorldState, *turns: SummarizedTurn, max_characters: int = 6):
    result = build_select_scene_image_world(max_characters=max_characters).apply(
        SelectSceneImageWorldRequest(state, turns)
    )
    assert isinstance(result, Success)
    return result.data


def labels(context) -> list[str]:
    return [character.label for character in context.characters]


def test_a_character_named_in_the_latest_turn_carries_appearance_conditions_and_items() -> None:
    context = select(world(), turn("Ich trete ein.", "Maren sieht sich in der Stube um."))

    maren = context.characters[0]
    assert maren.label == "Maren"
    assert maren.description == "28 Jahre alt, dunkle Locken, grüne Augen."
    assert [(c.name, c.description) for c in maren.conditions] == [
        ("verletzt", "Schnitt am linken Arm")
    ]
    assert [(i.label, i.description) for i in maren.items] == [
        ("Silberschwert", "Schlanke Klinge, Silbergriff."),
        ("Leinenhemd", "Helles Hemd."),
    ]


def test_a_character_carries_what_its_profile_says_about_its_looks() -> None:
    profile = CharacterProfile(
        age="um die 60", gender=Gender.MALE, appearance="breit, kahl", traits="mürrisch"
    )
    entities = tuple(
        replace(item, profile=profile) if item.id == BERTRAM else item
        for item in world().entities
    )

    bertram = select(world(entities=entities), turn("Hallo.", "Bertram nickt.")).characters[0]

    assert (bertram.age, bertram.gender, bertram.appearance) == (
        "um die 60",
        "männlich",
        "breit, kahl",
    )


def test_the_scene_location_is_taken_from_the_scene_pointer() -> None:
    context = select(world(), turn("Ich trete ein.", "Maren sieht sich um."))

    assert context.location.label == "Wirtshaus"
    assert context.location.description == "Niedrige Stube, Kaminfeuer, Holzbalken."


def test_without_a_scene_pointer_there_is_no_location() -> None:
    context = select(world(scene_location_ids=()), turn("Ich trete ein.", "Maren sieht sich um."))

    assert context.location is None


def test_only_characters_named_in_the_window_are_included() -> None:
    context = select(world(), turn("Ich grüße.", "Alma nickt Maren zu."))

    assert labels(context) == ["Maren", "Alma"] or labels(context) == ["Alma", "Maren"]
    assert "Bertram" not in labels(context)


def test_the_latest_turn_comes_before_earlier_turns_of_the_window() -> None:
    context = select(
        world(),
        turn("Ich frage.", "Der Wirt brummt eine Antwort."),
        turn("Ich gehe.", "Alma tritt ein."),
    )

    assert labels(context) == ["Alma", "Bertram"]


def test_an_alias_and_the_players_input_count_as_a_mention() -> None:
    context = select(world(), turn("Ich spreche mit der Kartografin.", "Es wird still."))

    assert labels(context) == ["Alma"]


def test_creatures_count_but_locations_items_and_factions_never_become_characters() -> None:
    context = select(
        world(),
        turn(
            "Weiter.",
            "Der Grauwolf knurrt im Wirtshaus; das Silberschwert und die Kartografengilde schweigen.",
        ),
    )

    assert labels(context) == ["Grauwolf"]
    assert context.characters[0].items == ()


def test_the_number_of_characters_is_capped_with_the_latest_mentions_first() -> None:
    context = select(
        world(),
        turn("Eins.", "Bertram sagt etwas."),
        turn("Zwei.", "Alma und Maren treten ein."),
        max_characters=2,
    )

    assert sorted(labels(context)) == ["Alma", "Maren"]


def test_a_world_without_matching_names_gives_an_empty_cast() -> None:
    context = select(world(), turn("Ich warte.", "Nichts geschieht."))

    assert context.characters == ()
