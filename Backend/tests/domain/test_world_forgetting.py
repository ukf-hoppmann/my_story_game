"""A figure forgets a fact: the entry stays, but no longer counts."""

from __future__ import annotations

import pytest

from story_game.domain import (
    ActorProfile,
    ActorRole,
    EntityKind,
    Fact,
    ForgetKnowledge,
    GrantKnowledge,
    InvariantCode,
    KnowledgeEntry,
    StorySequence,
    ValidationError,
    WorldEntity,
    WorldState,
)
from tests.ids import sid


def _actor(name: str) -> WorldEntity:
    return WorldEntity(
        sid(name.lower()),
        EntityKind.CHARACTER,
        name,
        actor=ActorProfile(ActorRole.NEUTRAL),
    )


MARA, BOB = _actor("Mara"), _actor("Bob")
FACT = Fact(sid("f1"), "Die Truhe ist leer.")


def _world() -> WorldState:
    return WorldState(
        entities=(MARA, BOB),
        facts=(FACT,),
        knowledge=(
            KnowledgeEntry(MARA.id, FACT.id, StorySequence(1)),
            KnowledgeEntry(BOB.id, FACT.id, StorySequence(2)),
        ),
    )


def _forget(world: WorldState, turn: int = 4) -> WorldState:
    return world.apply_operation(
        ForgetKnowledge(MARA.id, FACT.id, StorySequence(turn))
    )


def test_forgetting_keeps_the_entry_and_stamps_the_turn() -> None:
    world = _forget(_world())

    assert world.knowledge == (
        KnowledgeEntry(MARA.id, FACT.id, StorySequence(1), StorySequence(4)),
        KnowledgeEntry(BOB.id, FACT.id, StorySequence(2)),
    )
    assert world.facts == (FACT,)


def test_forgotten_knowledge_is_not_active() -> None:
    world = _forget(_world())

    assert world.active_knowledge == (
        KnowledgeEntry(BOB.id, FACT.id, StorySequence(2)),
    )


@pytest.mark.parametrize(
    "build",
    [
        lambda: _forget(_forget(_world())),
        lambda: _forget(WorldState(entities=(MARA, BOB), facts=(FACT,))),
        lambda: _world().apply_operation(
            ForgetKnowledge(MARA.id, sid("missing"), StorySequence(4))
        ),
    ],
)
def test_only_what_is_known_can_be_forgotten(build) -> None:
    with pytest.raises(ValidationError) as caught:
        build()

    assert caught.value.code is InvariantCode.KNOWLEDGE_NOT_KNOWN


def test_learning_again_replaces_the_forgotten_entry_behind_the_others() -> None:
    world = _forget(_world()).apply_operation(
        GrantKnowledge(KnowledgeEntry(MARA.id, FACT.id, StorySequence(6)))
    )

    assert world.knowledge == (
        KnowledgeEntry(BOB.id, FACT.id, StorySequence(2)),
        KnowledgeEntry(MARA.id, FACT.id, StorySequence(6)),
    )


def test_learning_what_is_still_known_stays_rejected() -> None:
    with pytest.raises(ValidationError) as caught:
        _world().apply_operation(
            GrantKnowledge(KnowledgeEntry(MARA.id, FACT.id, StorySequence(6)))
        )

    assert caught.value.code is InvariantCode.KNOWLEDGE_DUPLICATE
