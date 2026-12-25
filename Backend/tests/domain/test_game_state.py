from __future__ import annotations

from dataclasses import replace

import pytest

import story_game.domain as domain
from tests.ids import sid


def configuration() -> object:
    assert hasattr(domain, "GameConfiguration"), "GameState requires configuration"
    assert hasattr(domain, "PromptProfile"), "GameConfiguration requires a prompt profile"
    return domain.GameConfiguration(
        language="de",
        prompt_profile=domain.PromptProfile(
            genre="dark_fantasy",
            tone="balanced",
            prose_style="balanced",
            perspective="third_person_limited",
            pacing="balanced",
            control_mode="player",
            player_agency="strict",
            consequence="balanced",
            challenge="balanced",
            content_profile="teen",
        ),
        narrative_boundaries=("Keine sexualisierte Gewalt",),
        prompt_package_id="story.base",
        prompt_package_version="1",
    )


def test_prompt_profile_normalizes_its_explicit_option_ids() -> None:
    assert hasattr(domain, "PromptProfile")

    profile = domain.PromptProfile(
        genre=" dark_fantasy ",
        tone=" balanced ",
        prose_style=" balanced ",
        perspective=" third_person_limited ",
        pacing=" balanced ",
        control_mode=" player ",
        player_agency=" strict ",
        consequence=" balanced ",
        challenge=" balanced ",
        content_profile=" teen ",
    )

    assert profile.genre == "dark_fantasy"
    assert profile.content_profile == "teen"


def test_prompt_profile_rejects_an_empty_category_selection() -> None:
    assert hasattr(domain, "PromptProfile")

    with pytest.raises(domain.ValidationError):
        domain.PromptProfile(
            genre="dark_fantasy",
            tone="",
            prose_style="balanced",
            perspective="third_person_limited",
            pacing="balanced",
            control_mode="player",
            player_agency="strict",
            consequence="balanced",
            challenge="balanced",
            content_profile="teen",
        )


def test_prompt_profile_allows_an_unset_tone() -> None:
    profile = domain.PromptProfile(
        genre="dark_fantasy",
        tone=None,
        prose_style="balanced",
        perspective="third_person_limited",
        pacing="balanced",
        control_mode="player",
        player_agency="strict",
        consequence="balanced",
        challenge="balanced",
        content_profile="teen",
    )

    assert profile.tone is None


def test_prompt_profile_rejects_a_whitespace_only_tone() -> None:
    with pytest.raises(domain.ValidationError):
        domain.PromptProfile(
            genre="dark_fantasy",
            tone="   ",
            prose_style="balanced",
            perspective="third_person_limited",
            pacing="balanced",
            control_mode="player",
            player_agency="strict",
            consequence="balanced",
            challenge="balanced",
            content_profile="teen",
        )


def test_game_state_contains_configuration_world_and_story() -> None:
    state = domain.GameState(
        run_id=sid("run-1"),
        revision=domain.StateRevision(1),
        configuration=configuration(),
        world=domain.WorldState(),
        story=domain.StoryState(),
    )

    assert state.run_id == sid("run-1")
    assert not hasattr(state, "player_actor_id")


def test_game_state_validates_member_player_entity_against_world() -> None:
    assert hasattr(domain, "GameRunMember")
    state = domain.GameState(
        run_id=sid("run-1"),
        revision=domain.StateRevision(1),
        configuration=configuration(),
        world=domain.WorldState(),
        story=domain.StoryState(),
    )
    member = domain.GameRunMember(
        issuer="issuer",
        subject="subject",
        game_role=domain.GameRole.PLAYER,
        controlled_entity_ids=(sid("missing"),),
    )

    with pytest.raises(domain.InvalidReferenceError):
        state.validate_members((member,))


def test_game_state_rejects_membership_bound_to_non_player_actor() -> None:
    npc = domain.WorldEntity(
        id=sid("npc"),
        kind=domain.EntityKind.CHARACTER,
        label="Ein Wächter",
        actor=domain.ActorProfile(domain.ActorRole.NPC),
    )
    state = domain.GameState(
        run_id=sid("run-1"),
        revision=domain.StateRevision(1),
        configuration=configuration(),
        world=domain.WorldState(entities=(npc,)),
        story=domain.StoryState(),
    )
    member = domain.GameRunMember(
        issuer="issuer",
        subject="subject",
        game_role=domain.GameRole.OWNER,
        controlled_entity_ids=(npc.id,),
    )

    with pytest.raises(domain.InvalidReferenceError):
        state.validate_members((member,))


def test_game_state_validates_every_controlled_entity_of_a_membership() -> None:
    maren = domain.WorldEntity(
        id=sid("maren"),
        kind=domain.EntityKind.CHARACTER,
        label="Maren",
        actor=domain.ActorProfile(domain.ActorRole.PLAYER),
    )
    npc = domain.WorldEntity(
        id=sid("npc"),
        kind=domain.EntityKind.CHARACTER,
        label="Ein Wächter",
        actor=domain.ActorProfile(domain.ActorRole.NPC),
    )
    state = domain.GameState(
        run_id=sid("run-1"),
        revision=domain.StateRevision(1),
        configuration=configuration(),
        world=domain.WorldState(entities=(maren, npc)),
        story=domain.StoryState(),
    )
    member = domain.GameRunMember(
        issuer="issuer",
        subject="subject",
        game_role=domain.GameRole.OWNER,
        controlled_entity_ids=(maren.id, npc.id),
    )

    with pytest.raises(domain.InvalidReferenceError):
        state.validate_members((member,))


def test_game_state_accepts_membership_with_multiple_valid_controlled_entities() -> None:
    maren = domain.WorldEntity(
        id=sid("maren"),
        kind=domain.EntityKind.CHARACTER,
        label="Maren",
        actor=domain.ActorProfile(domain.ActorRole.PLAYER),
    )
    jonas = domain.WorldEntity(
        id=sid("jonas"),
        kind=domain.EntityKind.CHARACTER,
        label="Jonas",
        actor=domain.ActorProfile(domain.ActorRole.PLAYER),
    )
    state = domain.GameState(
        run_id=sid("run-1"),
        revision=domain.StateRevision(1),
        configuration=configuration(),
        world=domain.WorldState(entities=(maren, jonas)),
        story=domain.StoryState(),
    )
    member = domain.GameRunMember(
        issuer="issuer",
        subject="subject",
        game_role=domain.GameRole.OWNER,
        controlled_entity_ids=(maren.id, jonas.id),
    )

    state.validate_members((member,))


def _state(run: str, revision: int, *, tone: str = "balanced", facts: tuple = ()) -> domain.GameState:
    config = configuration()
    if tone != "balanced":
        config = domain.GameConfiguration(
            language=config.language,
            prompt_profile=domain.PromptProfile(
                genre="dark_fantasy",
                tone=tone,
                prose_style="balanced",
                perspective="third_person_limited",
                pacing="balanced",
                control_mode="player",
                player_agency="strict",
                consequence="balanced",
                challenge="balanced",
                content_profile="teen",
            ),
            narrative_boundaries=config.narrative_boundaries,
            prompt_package_id=config.prompt_package_id,
            prompt_package_version=config.prompt_package_version,
        )
    return domain.GameState(
        run_id=sid(run),
        revision=domain.StateRevision(revision),
        configuration=config,
        world=domain.WorldState(facts=facts),
        story=domain.StoryState(),
    )


def test_rewound_to_copies_world_and_story_of_the_target_into_the_next_revision() -> None:
    fact = domain.Fact(sid("later-fact"), "Später entstanden.")
    current = _state("run-1", 5, tone="grim", facts=(fact,))
    target = _state("run-1", 2)

    rewound = current.rewound_to(target)

    assert rewound.revision == domain.StateRevision(6)
    assert rewound.world == target.world
    assert rewound.story == target.story
    assert rewound.configuration == current.configuration


def test_rewound_to_keeps_what_the_user_edited_about_a_character() -> None:
    brina = domain.WorldEntity(sid("brina"), domain.EntityKind.CHARACTER, "Brina")
    target = replace(_state("run-1", 2), world=domain.WorldState(entities=(brina,)))
    edit = domain.EditCharacter(brina.id, "Neu.", domain.CharacterProfile(age="50"))
    current = replace(target, revision=domain.StateRevision(3)).apply(
        domain.ApprovedChangeSet(sid("edit"), domain.StateRevision(3), (edit,))
    )

    rewound = current.rewound_to(target)

    assert rewound.world.entity(brina.id).profile.age == "50"
    assert rewound.world.entity(brina.id).description == "Neu."


def test_rewound_to_rejects_a_target_that_is_not_older_or_of_another_run() -> None:
    current = _state("run-1", 3)

    with pytest.raises(domain.ChangeRejectedError):
        current.rewound_to(_state("run-1", 3))
    with pytest.raises(domain.ChangeRejectedError):
        current.rewound_to(_state("run-2", 1))
