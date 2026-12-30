"""Profiles in the shared approval: a turn fills what is empty, nothing else."""

from __future__ import annotations

from itertools import count

from story_game.application.world_approval.build_approve_world_changes import (
    build_approve_world_changes,
)
from story_game.application.world_approval.approve_initial_world import (
    ApproveInitialWorldRequest,
    build_approve_initial_world,
)
from story_game.application.world_approval.approve_world_changes import (
    ApproveWorldChangesRequest,
)
from story_game.application.diagnostics import (
    CleanCause,
    ProposalItemCleaned,
    ProposalOrigin,
)
from story_game.application.llm import (
    CandidateCondition,
    CandidateEntity,
    CandidateEntityUpdate,
    CandidateLink,
    CandidateProfile,
    TurnChangeCandidate,
)
from story_game.domain import (
    ActorProfile,
    ActorRole,
    CharacterProfile,
    EntityKind,
    Gender,
    RelationKind,
    WorldEntity,
    WorldState,
)
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.ids import sid
from tests.helpers.opening_candidate import opening_candidate

BRINA = WorldEntity(
    sid("brina"),
    EntityKind.CHARACTER,
    "Brina",
    "Führt die Bibliothek.",
    profile=CharacterProfile(age="Mitte 30"),
)
LAMP = WorldEntity(sid("lamp"), EntityKind.ITEM, "Lampe")
WORLD = WorldState(entities=(BRINA, LAMP))


def play(*, new=(), updates=()) -> tuple[WorldState, list[tuple]]:
    """The world after the turn and what was reported as cleaned."""
    numbers = count(1)
    diagnostics = FakeDiagnosticsLog()
    changes = build_approve_world_changes(lambda: sid(f"id-{next(numbers)}"), diagnostics).apply(
        ApproveWorldChangesRequest(
            world=WORLD,
            candidate=TurnChangeCandidate(new_entities=new, entity_updates=updates),
            origin=ProposalOrigin.TURN,
            entity_handles={"e1": BRINA.id, "e2": LAMP.id},
        )
    ).data
    world = WORLD
    for item in changes.operations:
        world = world.apply_operation(item.operation)
    return world, [
        (event.area, event.index, event.cause, event.count)
        for event in diagnostics.recorded
        if isinstance(event, ProposalItemCleaned)
    ]


def named(world: WorldState, label: str) -> WorldEntity:
    (entity,) = [item for item in world.entities if item.label == label]
    return entity


def character(ref: str, label: str, description: str = "", **profile: str) -> CandidateEntity:
    return CandidateEntity(
        ref,
        EntityKind.CHARACTER,
        label,
        description,
        profile=CandidateProfile(**profile) if profile else None,
    )


def test_a_new_character_gets_what_the_narration_names() -> None:
    world, cleaned = play(
        new=(character("n1", "Odo", age="um die 60", traits="unbekannt"),)
    )

    assert named(world, "Odo").profile == CharacterProfile(age="um die 60")
    assert cleaned == [("new_entities", 0, CleanCause.UNUSABLE_PROFILE_TEXT, 1)]


def test_the_description_of_a_character_is_never_taken_from_the_model() -> None:
    lamp = CandidateEntity("n2", EntityKind.ITEM, "Schirm", "Schwarz, verbogen.")

    world, cleaned = play(new=(character("n1", "Odo", "Steht am Fenster."), lamp))

    assert named(world, "Odo").description == ""
    assert named(world, "Schirm").description == "Schwarz, verbogen."
    assert cleaned == [("new_entities", 0, CleanCause.CHARACTER_DESCRIPTION, 1)]


def test_an_update_fills_only_empty_fields() -> None:
    world, cleaned = play(
        updates=(
            CandidateEntityUpdate(
                "e1", profile=CandidateProfile(age="20", gender=Gender.FEMALE)
            ),
        )
    )

    brina = world.entity(BRINA.id)
    assert brina.profile == CharacterProfile(age="Mitte 30", gender=Gender.FEMALE)
    assert brina.description == "Führt die Bibliothek."
    assert cleaned == [("entity_updates", 0, CleanCause.PROFILE_ALREADY_FILLED, 1)]


def test_the_first_of_two_updates_fills_a_field() -> None:
    world, _ = play(
        updates=(
            CandidateEntityUpdate("e1", profile=CandidateProfile(gender=Gender.FEMALE)),
            CandidateEntityUpdate(
                "e1",
                (CandidateCondition("blind"),),
                profile=CandidateProfile(gender=Gender.MALE, abilities="schwimmt"),
            ),
        )
    )

    brina = world.entity(BRINA.id)
    assert (brina.profile.gender, brina.profile.abilities) == (Gender.FEMALE, "schwimmt")
    assert [item.name for item in brina.conditions] == ["blind"]


def test_a_character_proposed_again_as_new_fills_the_existing_one() -> None:
    world, _ = play(
        new=(character("n1", "Brina", age="20", appearance="graue Augen"),),
        updates=(CandidateEntityUpdate("e1", (CandidateCondition("blind"),)),),
    )

    brina = world.entity(BRINA.id)
    assert len(world.entities) == 2
    assert brina.profile == CharacterProfile(age="Mitte 30", appearance="graue Augen")
    assert [item.name for item in brina.conditions] == ["blind"]


def test_two_new_entries_for_one_character_are_filled_together() -> None:
    world, _ = play(
        new=(
            character("n1", "Odo", age="60"),
            character("n2", "Odo", age="70", gender=Gender.MALE),
        )
    )

    assert named(world, "Odo").profile == CharacterProfile(age="60", gender=Gender.MALE)


def test_other_kinds_have_no_profile() -> None:
    world, cleaned = play(
        new=(
            CandidateEntity(
                "n1", EntityKind.CREATURE, "Wolf", profile=CandidateProfile(age="alt")
            ),
        ),
        updates=(CandidateEntityUpdate("e2", profile=CandidateProfile(age="alt")),),
    )

    assert named(world, "Wolf").profile == CharacterProfile()
    assert world.entity(LAMP.id) == LAMP
    assert cleaned == [
        ("new_entities", 0, CleanCause.UNUSABLE_PROFILE_TEXT, 1),
        ("entity_updates", 0, CleanCause.UNUSABLE_PROFILE_TEXT, 1),
    ]


def test_a_handle_in_a_profile_text_becomes_the_name() -> None:
    world, _ = play(new=(character("n1", "Odo", background="Bruder von e1"),))

    assert named(world, "Odo").profile.background == "Bruder von Brina"


def test_the_game_start_follows_the_same_rules() -> None:
    world = build_approve_initial_world().apply(
        ApproveInitialWorldRequest(
            opening_candidate(
                entities=(
                    character("a", "Odo", "Lehnt am Tor.", gender=Gender.MALE, age="unklar"),
                )
            )
        )
    ).data

    assert world.entities[0].description == ""
    assert world.entities[0].profile == CharacterProfile(gender=Gender.MALE)


STRANGER = WorldEntity(
    sid("stranger"),
    EntityKind.CHARACTER,
    "hagere Frau",
    actor=ActorProfile(ActorRole.NEUTRAL),
    aliases=("Botin",),
)


def meet(*, new=(), updates=(), links=()) -> tuple[WorldState, list[tuple]]:
    """Like ``play``, in a world with a character whose name is not known yet."""
    numbers = count(1)
    diagnostics = FakeDiagnosticsLog()
    world = WorldState(entities=(BRINA, LAMP, STRANGER))
    changes = build_approve_world_changes(lambda: sid(f"id-{next(numbers)}"), diagnostics).apply(
        ApproveWorldChangesRequest(
            world=world,
            candidate=TurnChangeCandidate(
                new_entities=new, entity_updates=updates, added_links=links
            ),
            origin=ProposalOrigin.TURN,
            entity_handles={"e1": BRINA.id, "e2": LAMP.id, "e3": STRANGER.id},
        )
    ).data
    for item in changes.operations:
        world = world.apply_operation(item.operation)
    return world, [
        (event.area, event.index, event.cause, event.count)
        for event in diagnostics.recorded
        if isinstance(event, ProposalItemCleaned)
    ]


def test_a_character_is_called_by_the_name_it_states() -> None:
    world, cleaned = meet(
        updates=(
            CandidateEntityUpdate(
                "e3",
                (CandidateCondition("müde"),),
                aliases=("Botin", "Marte"),
                profile=CandidateProfile(age="um die 50"),
                new_name="Marte",
            ),
        )
    )

    marte = world.entity(STRANGER.id)
    assert (marte.label, marte.aliases) == ("Marte", ("hagere Frau", "Botin"))
    assert marte.profile == CharacterProfile(age="um die 50", name_settled=True)
    assert [item.name for item in marte.conditions] == ["müde"]
    assert cleaned == []


def test_a_character_named_and_proposed_again_as_new_stays_one() -> None:
    """The shape of the duplicate in the second test game."""
    world, _ = meet(
        new=(character("n1", "Marte", age="um die 50"),),
        updates=(CandidateEntityUpdate("e3", new_name="Marte"),),
        links=(CandidateLink("n1", "e2", RelationKind.POSSESSES),),
    )

    marte = world.entity(STRANGER.id)
    assert len(world.entities) == 3
    assert (marte.label, marte.aliases) == ("Marte", ("hagere Frau", "Botin"))
    assert marte.profile == CharacterProfile(age="um die 50", name_settled=True)
    assert [(link.source_id, link.target_id) for link in world.links] == [
        (STRANGER.id, LAMP.id)
    ]


def test_an_alias_from_an_update_counts_when_the_same_turn_proposes_a_character() -> None:
    world, _ = meet(
        new=(character("n1", "Marte", age="um die 50"),),
        updates=(CandidateEntityUpdate("e3", aliases=("Marte",)),),
    )

    stranger = world.entity(STRANGER.id)
    assert len(world.entities) == 3
    assert (stranger.label, stranger.aliases) == ("hagere Frau", ("Botin", "Marte"))
    assert stranger.profile == CharacterProfile(age="um die 50")


def test_an_alias_that_belongs_to_someone_else_does_not_attract_a_duplicate() -> None:
    """Brina comes first in the world, but the name was the stranger's before."""
    world, _ = meet(
        new=(character("n1", "Botin", traits="wach"),),
        updates=(CandidateEntityUpdate("e1", aliases=("Botin",)),),
    )

    assert world.entity(STRANGER.id).profile.traits == "wach"
    assert world.entity(BRINA.id).profile == BRINA.profile


def test_a_name_that_cannot_be_used_is_reported_and_the_rest_stays() -> None:
    world, cleaned = meet(
        updates=(
            CandidateEntityUpdate("e3", (CandidateCondition("müde"),), new_name="Brina"),
        )
    )

    stranger = world.entity(STRANGER.id)
    assert (stranger.label, stranger.aliases) == ("hagere Frau", ("Botin",))
    assert [item.name for item in stranger.conditions] == ["müde"]
    assert cleaned == [("entity_updates", 0, CleanCause.UNUSABLE_NAME, 1)]
