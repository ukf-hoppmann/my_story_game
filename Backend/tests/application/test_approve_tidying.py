"""Which of the model's tidying proposals are approved (TASK-096)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from story_game.application.diagnostics import DropCause, ProposalItemDropped
from story_game.application.llm import (
    CandidateEntityUpdate,
    CandidateFact,
    CandidateKnowledge,
    CandidateRemoval,
    ObsoleteEntry,
    ObsoleteReason,
)
from story_game.application.world_tidying.models import TidyProposal
from story_game.domain import (
    Fact,
    KnowledgeEntry,
    StorySequence,
    Visibility,
    WorldState,
)
from tests.application.whereabouts_world import (
    CHEST,
    COIN,
    CUP,
    DAGGER,
    HOST,
    JORIN,
    Run,
    contains,
    located,
    new_item,
    possesses,
    proposal,
    tavern,
)
from tests.ids import sid

DEBT, SECRET = sid("f-debt"), sid("f-secret")


def world() -> WorldState:
    return replace(
        tavern(),
        facts=(
            Fact(DEBT, "Jorin schuldet dem Wirt Geld.", subject_id=JORIN),
            Fact(SECRET, "Im Keller liegt Gold.", visibility=Visibility.actor_known(HOST)),
        ),
        knowledge=(KnowledgeEntry(HOST, SECRET, StorySequence(1)),),
    )


HANDLES = {"f1": DEBT, "f2": SECRET, "i1": CUP, "i2": DAGGER, "i3": COIN, "i4": CHEST}


def tidying(*handles: str, handle_map=HANDLES) -> TidyProposal:
    return TidyProposal(
        tuple(ObsoleteEntry(h, ObsoleteReason.DONE) for h in handles), handle_map
    )


def run(*handles: str, base: WorldState | None = None, turn=None, **more) -> Run:
    return Run(
        turn or proposal(),
        base or world(),
        tidying=tidying(*handles),
        fact_handles={"x1": DEBT, "x2": SECRET},
        **more,
    )


def gone(result: Run) -> set:
    return {e.id for e in result.after.entities if e.inactive_at is not None} | {
        f.id for f in result.after.facts if f.inactive_at is not None
    }


def causes(result: Run) -> list:
    return [(d.index, d.cause) for d in result.changes.dropped if d.area == "obsolete"]


def test_a_fact_leaves_with_the_turn() -> None:
    result = run("f1")

    assert gone(result) == {DEBT}
    assert result.after.fact(DEBT).inactive_at == StorySequence(3)


def test_a_secret_takes_the_knowledge_with_it() -> None:
    result = run("f2")

    assert gone(result) == {SECRET}
    assert result.after.active_knowledge == ()


def test_an_owned_item_takes_its_link_with_it() -> None:
    result = run("i1")

    assert gone(result) == {CUP}
    assert result.after.active_links == tuple(
        link for link in result.after.links if CUP not in (link.source_id, link.target_id)
    )


def test_at_most_five_facts_and_three_items_leave() -> None:
    facts = tuple(Fact(sid(f"n{i}"), f"Satz {i}.") for i in range(7))
    handles = {f"f{i}": fact.id for i, fact in enumerate(facts)}
    handles |= {"i1": CUP, "i2": DAGGER, "i3": COIN, "i4": CHEST}
    base = replace(world(), facts=facts, knowledge=())
    # The chest holds the coin; here only the number of items matters.
    result = Run(
        proposal(),
        base,
        tidying=tidying(*handles, handle_map=handles),
    )

    assert gone(result) == {*(fact.id for fact in facts[:5]), CUP, DAGGER, COIN}
    assert [cause for _, cause in causes(result)] == [DropCause.OVER_LIMIT] * 3


def test_an_unknown_or_repeated_handle_is_dropped() -> None:
    result = run("zz", "f1", "f1")

    assert gone(result) == {DEBT}
    assert causes(result) == [(0, DropCause.UNKNOWN_REFERENCE), (2, DropCause.DUPLICATE)]


def test_every_drop_is_reported_without_model_text() -> None:
    result = run("zz")

    events = [
        e for e in result.diagnostics.recorded if isinstance(e, ProposalItemDropped)
    ]
    assert [(e.area, e.index, e.cause) for e in events] == [
        ("obsolete", 0, DropCause.UNKNOWN_REFERENCE)
    ]
    assert "zz" not in str(events[0].log_fields())


@pytest.mark.parametrize(
    ("handle", "turn"),
    [
        pytest.param("i1", proposal(added=(possesses("e2", "e6"),)), id="new-owner"),
        pytest.param("i1", proposal(added=(located("e6", "e5"),)), id="moved"),
        pytest.param("i1", proposal(added=(possesses("e1", "e6"),)), id="owner-again"),
        pytest.param("i1", proposal(removed=("l2",)), id="link-removed"),
        pytest.param(
            "i1", proposal(entity_updates=(CandidateEntityUpdate("e6"),)), id="updated"
        ),
        pytest.param(
            "i1", proposal(new_entities=(new_item("n1", "Becher"),)), id="named-again"
        ),
        pytest.param(
            "i1",
            proposal(added_facts=(CandidateFact("Er ist aus Zinn.", "e6"),)),
            id="new-fact-about-it",
        ),
        pytest.param(
            "i1",
            proposal(deactivated_entities=(CandidateRemoval("e6"),)),
            id="already-gone",
        ),
        pytest.param(
            "f1",
            proposal(added_facts=(CandidateFact("Jorin schuldet dem Wirt Geld.", "e1"),)),
            id="stated-again",
        ),
        pytest.param(
            "f2",
            proposal(knowledge=(CandidateKnowledge("e1", fact_handle="x2"),)),
            id="learned",
        ),
        pytest.param(
            "f2",
            proposal(knowledge=(CandidateKnowledge("e2", fact_handle="x2"),)),
            id="known-again",
        ),
        pytest.param(
            "f1", proposal(removed_facts=(CandidateRemoval("x1"),)), id="refuted"
        ),
        pytest.param(
            "i4",
            proposal(new_entities=(new_item("n1", "Ring"),), added=(contains("e8", "n1"),)),
            id="something-put-into-it",
        ),
    ],
)
def test_what_the_same_turn_uses_stays(handle, turn) -> None:
    result = run(handle, turn=turn)

    assert [index for index, _ in causes(result)] == [0]
    target = HANDLES[handle]
    assert not [o for o in result.changes.tidied]
    if turn.removed_facts:
        assert target not in {f.id for f in result.after.facts}
    else:
        assert (target in gone(result)) is bool(turn.deactivated_entities)


def test_the_other_rules_apply_even_to_what_is_used() -> None:
    """A scene change still leaves the item behind that the turn just moved."""
    result = run(
        "i4",
        turn=proposal(scene=("e5",), entity_updates=(CandidateEntityUpdate("e8"),)),
    )

    assert CHEST in gone(result)


def test_without_a_turn_number_nothing_leaves() -> None:
    result = run("f1", sequence=None)

    assert gone(result) == set()


def test_without_a_proposal_nothing_changes() -> None:
    result = Run(proposal(), world())

    assert gone(result) == set()


def known_world(*more: KnowledgeEntry) -> WorldState:
    base = world()
    return replace(base, knowledge=(*base.knowledge, *more))


def forgets(knower: str, fact_handle: str):
    return proposal(
        forgotten_knowledge=(CandidateKnowledge(knower, fact_handle=fact_handle),)
    )


def test_a_fact_that_is_just_forgotten_is_not_in_use() -> None:
    base = known_world(KnowledgeEntry(HOST, DEBT, StorySequence(1)))

    result = run("f1", base=base, turn=forgets("e2", "x1"))

    assert gone(result) == {DEBT}
    assert causes(result) == []


def test_a_secret_whose_visibility_stays_leaves_when_forgotten() -> None:
    base = known_world(KnowledgeEntry(JORIN, SECRET, StorySequence(2)))

    result = run("f2", base=base, turn=forgets("e1", "x2"))

    assert gone(result) == {SECRET}
    assert causes(result) == []


def test_a_secret_whose_visibility_changes_waits_for_the_next_pass() -> None:
    result = run("f2", turn=forgets("e2", "x2"))

    assert gone(result) == set()
    assert causes(result) == [(0, DropCause.STILL_IN_USE)]
    assert result.after.fact(SECRET).visibility == Visibility.director_only()
