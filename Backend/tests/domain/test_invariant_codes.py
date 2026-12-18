"""Domain rejections carry a stable code and the ID of the affected object."""

from __future__ import annotations

import pytest

from story_game.domain import (
    ActorProfile,
    ActorRole,
    EntityKind,
    EntityLink,
    Fact,
    Goal,
    GoalKind,
    InvalidReferenceError,
    InvariantCode,
    KnowledgeEntry,
    RelationKind,
    StorySequence,
    ValidationError,
    WorldEntity,
    WorldState,
)
from tests.ids import sid

_ACTOR = ActorProfile(ActorRole.NEUTRAL)
MARA = WorldEntity(sid("mara"), EntityKind.CHARACTER, "Mara", actor=_ACTOR)
BOB = WorldEntity(sid("bob"), EntityKind.CHARACTER, "Bob", actor=_ACTOR)
KEY = WorldEntity(sid("key"), EntityKind.ITEM, "Schlüssel")
LAMP = WorldEntity(sid("lamp"), EntityKind.ITEM, "Lampe")
HARBOR = WorldEntity(sid("harbor"), EntityKind.LOCATION, "Hafen")
GUILD = WorldEntity(sid("guild"), EntityKind.FACTION, "Gilde")


def _link(name: str, source: WorldEntity, target: WorldEntity, kind: RelationKind):
    return EntityLink(sid(name), source.id, target.id, kind)


def _world(*links: EntityLink, entities=(MARA, BOB, KEY, LAMP, HARBOR, GUILD)) -> WorldState:
    return WorldState(entities=tuple(entities), links=links)


@pytest.mark.parametrize(
    ("build", "code", "subject"),
    [
        (
            lambda: _world(_link("l", KEY, LAMP, RelationKind.POSSESSES)),
            InvariantCode.POSSESSES_SOURCE_NOT_ACTOR,
            "l",
        ),
        (
            lambda: _world(_link("l", MARA, HARBOR, RelationKind.POSSESSES)),
            InvariantCode.POSSESSES_TARGET_NOT_ITEM,
            "l",
        ),
        (
            lambda: _world(
                _link("a", MARA, KEY, RelationKind.POSSESSES),
                _link("b", BOB, KEY, RelationKind.POSSESSES),
            ),
            InvariantCode.POSSESSES_DUPLICATE_OWNER,
            "b",
        ),
        (
            lambda: _world(_link("l", MARA, KEY, RelationKind.LOCATED_IN)),
            InvariantCode.LOCATED_IN_TARGET_NOT_LOCATION,
            "l",
        ),
        (
            lambda: _world(
                _link("a", MARA, HARBOR, RelationKind.LOCATED_IN),
                _link("b", MARA, HARBOR, RelationKind.LOCATED_IN),
            ),
            InvariantCode.LOCATED_IN_DUPLICATE,
            "b",
        ),
        (
            lambda: _world(_link("l", KEY, HARBOR, RelationKind.CONTAINS)),
            InvariantCode.CONTAINS_LOCATION_IN_ITEM,
            "l",
        ),
        (
            lambda: _world(_link("l", MARA, KEY, RelationKind.MEMBER_OF)),
            InvariantCode.MEMBER_OF_TARGET_NOT_FACTION,
            "l",
        ),
        (
            lambda: _world(_link("l", MARA, KEY, RelationKind.KNOWS)),
            InvariantCode.KNOWS_REQUIRES_ACTORS,
            "l",
        ),
        (
            lambda: WorldState(
                entities=(MARA,),
                links=(EntityLink(sid("l"), MARA.id, sid("x"), RelationKind.KNOWS),),
            ),
            InvariantCode.LINK_UNKNOWN_ENTITY,
            "l",
        ),
        (
            lambda: WorldState(
                entities=(MARA,), facts=(Fact(sid("f"), "x", subject_id=sid("x")),)
            ),
            InvariantCode.FACT_UNKNOWN_SUBJECT,
            "f",
        ),
        (
            lambda: WorldState(
                entities=(MARA,),
                goals=(Goal(sid("g"), GoalKind.MAIN, "t", "d", related_entity_ids=(sid("x"),)),),
            ),
            InvariantCode.GOAL_UNKNOWN_ENTITY,
            "g",
        ),
        (
            lambda: WorldState(entities=(HARBOR,), scene_location_ids=(HARBOR.id, HARBOR.id)),
            InvariantCode.SCENE_DUPLICATE,
            None,
        ),
        (
            lambda: WorldState(entities=(HARBOR,), scene_location_ids=(sid("x"),)),
            InvariantCode.SCENE_UNKNOWN_ENTITY,
            "x",
        ),
        (
            lambda: WorldState(entities=(MARA,), scene_location_ids=(MARA.id,)),
            InvariantCode.SCENE_NOT_LOCATION,
            "mara",
        ),
    ],
)
def test_world_invariants_report_code_and_subject(build, code, subject) -> None:
    with pytest.raises(ValidationError) as caught:
        build()
    assert caught.value.code is code
    assert caught.value.subject_id == (None if subject is None else sid(subject))


def test_knowledge_invariants_have_codes() -> None:
    fact = Fact(sid("f"), "x")
    base = {"entities": (MARA, KEY), "facts": (fact,)}
    with pytest.raises(InvalidReferenceError) as caught:
        WorldState(**base, knowledge=(KnowledgeEntry(KEY.id, fact.id, StorySequence(1)),))
    assert caught.value.code is InvariantCode.KNOWLEDGE_ACTOR_INVALID
    with pytest.raises(InvalidReferenceError) as caught:
        WorldState(**base, knowledge=(KnowledgeEntry(MARA.id, sid("x"), StorySequence(1)),))
    assert caught.value.code is InvariantCode.KNOWLEDGE_UNKNOWN_FACT
    entry = KnowledgeEntry(MARA.id, fact.id, StorySequence(1))
    with pytest.raises(ValidationError) as caught:
        WorldState(**base, knowledge=(entry, entry))
    assert caught.value.code is InvariantCode.KNOWLEDGE_DUPLICATE


def test_link_construction_codes_and_subject() -> None:
    cases = [
        (dict(source_id=sid("a"), target_id=sid("a")), InvariantCode.LINK_SELF_REFERENCE),
        (
            dict(source_id=sid("a"), target_id=sid("b"), quantity=0, kind=RelationKind.POSSESSES),
            InvariantCode.LINK_QUANTITY_NOT_POSITIVE,
        ),
        (
            dict(source_id=sid("a"), target_id=sid("b"), quantity=2, kind=RelationKind.KNOWS),
            InvariantCode.LINK_QUANTITY_KIND,
        ),
    ]
    for kwargs, code in cases:
        kwargs.setdefault("kind", RelationKind.KNOWS)
        with pytest.raises(ValidationError) as caught:
            EntityLink(sid("l"), **kwargs)
        assert caught.value.code is code
        assert caught.value.subject_id == sid("l")


def test_default_code_is_unclassified_and_text_is_unchanged() -> None:
    assert ValidationError("x").code is InvariantCode.UNCLASSIFIED
    assert ValidationError("x").subject_id is None
    with pytest.raises(ValidationError, match="Nur Akteure können Gegenstände besitzen"):
        _world(_link("l", KEY, LAMP, RelationKind.POSSESSES))
