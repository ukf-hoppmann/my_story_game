"""Knowledge and visibility in the shared world-change approval."""

from __future__ import annotations

from itertools import count

from story_game.application.diagnostics import (
    DropCause,
    ProposalItemDropped,
    ProposalOrigin,
    ProposalPartiallyApproved,
)
from story_game.application.llm import (
    CandidateEntity,
    CandidateFact,
    CandidateKnowledge,
    CandidateLifetime,
    CandidateRemoval,
    TurnChangeCandidate,
)
from story_game.application.world_approval.approve_world_changes import (
    ApproveWorldChangesRequest,
)
from story_game.application.world_approval.build_approve_world_changes import (
    build_approve_world_changes,
)
from story_game.domain import (
    ActorProfile,
    ActorRole,
    EntityKind,
    Fact,
    ForgetKnowledge,
    GrantKnowledge,
    InvariantCode,
    KnowledgeEntry,
    SetFactVisibility,
    StorySequence,
    Visibility,
    WorldEntity,
    WorldState,
)
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.ids import sid


MIRA, JONAS, LIO, HALL = sid("mira"), sid("jonas"), sid("lio"), sid("hall")
OPEN_FACT, SECRET_FACT = sid("f-open"), sid("f-secret")
HANDLES = {"e1": MIRA, "e2": JONAS, "e3": LIO, "e4": HALL}
FACT_HANDLES = {"f1": OPEN_FACT, "f2": SECRET_FACT}


def _actor(entity_id, label, role=ActorRole.NEUTRAL) -> WorldEntity:
    return WorldEntity(
        entity_id, EntityKind.CHARACTER, label, actor=ActorProfile(role)
    )


def world() -> WorldState:
    return WorldState(
        entities=(
            _actor(MIRA, "Mira", ActorRole.PLAYER),
            _actor(JONAS, "Jonas"),
            _actor(LIO, "Lio"),
            WorldEntity(HALL, EntityKind.LOCATION, "Halle"),
        ),
        facts=(
            Fact(OPEN_FACT, "Die Halle ist alt."),
            Fact(
                SECRET_FACT,
                "Lio ist der Erbe.",
                visibility=Visibility.actor_known(LIO),
            ),
        ),
        knowledge=(KnowledgeEntry(LIO, SECRET_FACT, StorySequence(1)),),
    )


def approve(candidate, *, sequence: int | None = 3, before: WorldState | None = None):
    before = before or world()
    numbers = count(1)
    diagnostics = FakeDiagnosticsLog()
    approved = build_approve_world_changes(
        lambda: sid(f"id-{next(numbers)}"), diagnostics
    ).apply(
        ApproveWorldChangesRequest(
            world=before,
            candidate=candidate,
            origin=ProposalOrigin.TURN,
            entity_handles=HANDLES,
            fact_handles=FACT_HANDLES,
            sequence=None if sequence is None else StorySequence(sequence),
        )
    ).data
    result = before
    for item in approved.operations:
        result = result.apply_operation(item.operation)
    return result, approved, diagnostics


def knows(state: WorldState, fact_id) -> list[tuple[object, int]]:
    return [
        (entry.actor_id, entry.learned_at.value)
        for entry in state.knowledge
        if entry.fact_id == fact_id
    ]


def new_fact(state: WorldState) -> Fact:
    (fact,) = [f for f in state.facts if f.id not in (OPEN_FACT, SECRET_FACT)]
    return fact


def dropped(diagnostics) -> list[tuple[str, int, DropCause, InvariantCode | None]]:
    return [
        (e.area, e.index, e.cause, e.code)
        for e in diagnostics.recorded
        if isinstance(e, ProposalItemDropped)
    ]


def test_a_new_secret_fact_gets_its_knowers_and_visibility() -> None:
    state, approved, diagnostics = approve(
        TurnChangeCandidate(
            added_facts=(CandidateFact("Jonas hat den Schlüssel.", "e2", secret=True),),
            knowledge=(
                CandidateKnowledge("e2", added_fact=0),
                CandidateKnowledge("e3", added_fact=0),
            ),
        )
    )

    fact = new_fact(state)
    assert fact.visibility == Visibility.actor_known(JONAS)
    assert knows(state, fact.id) == [(JONAS, 3), (LIO, 3)]
    assert dropped(diagnostics) == []
    kinds = [type(item.operation) for item in approved.operations]
    assert kinds.count(GrantKnowledge) == 2 and kinds.count(SetFactVisibility) == 1


def test_a_secret_fact_of_the_player_is_player_known_and_unknown_is_director_only() -> None:
    state, _, _ = approve(
        TurnChangeCandidate(
            added_facts=(
                CandidateFact("Mira hat gelogen.", "e1", secret=True),
                CandidateFact("Unter der Halle liegt ein Grab.", "e4", secret=True),
            ),
            knowledge=(CandidateKnowledge("e1", added_fact=0),),
        )
    )

    by_statement = {f.statement: f.visibility for f in state.facts}
    assert by_statement["Mira hat gelogen."] == Visibility.player_known()
    assert by_statement["Unter der Halle liegt ein Grab."] == Visibility.director_only()


def test_an_open_new_fact_stays_public_and_without_start_number_counts_from_one() -> None:
    state, approved, _ = approve(
        TurnChangeCandidate(
            added_facts=(CandidateFact("Es brennt.", None),),
            knowledge=(CandidateKnowledge("e2", added_fact=0),),
        ),
        sequence=None,
    )

    fact = new_fact(state)
    assert fact.visibility == Visibility.public()
    assert knows(state, fact.id) == [(JONAS, 1)]
    assert not any(
        isinstance(item.operation, SetFactVisibility) for item in approved.operations
    )


def test_learning_a_secret_fact_derives_the_visibility_again() -> None:
    state, _, _ = approve(
        TurnChangeCandidate(knowledge=(CandidateKnowledge("e1", fact_handle="f2"),))
    )

    assert knows(state, SECRET_FACT) == [(LIO, 1), (MIRA, 3)]
    assert state.fact(SECRET_FACT).visibility == Visibility.player_known()


def test_another_actor_learning_a_secret_keeps_the_first_knower() -> None:
    state, approved, _ = approve(
        TurnChangeCandidate(knowledge=(CandidateKnowledge("e2", fact_handle="f2"),))
    )

    assert state.fact(SECRET_FACT).visibility == Visibility.actor_known(LIO)
    assert not any(
        isinstance(item.operation, SetFactVisibility) for item in approved.operations
    )


def test_a_public_fact_stays_public_when_someone_learns_it() -> None:
    state, _, _ = approve(
        TurnChangeCandidate(knowledge=(CandidateKnowledge("e2", fact_handle="f1"),))
    )

    assert knows(state, OPEN_FACT) == [(JONAS, 3)]
    assert state.fact(OPEN_FACT).visibility == Visibility.public()


def test_knowledge_of_a_duplicate_new_fact_goes_to_the_existing_one() -> None:
    state, _, diagnostics = approve(
        TurnChangeCandidate(
            added_facts=(CandidateFact("Die Halle ist alt.", None, secret=True),),
            knowledge=(CandidateKnowledge("e2", added_fact=0),),
        )
    )

    assert len(state.facts) == 2
    assert knows(state, OPEN_FACT) == [(JONAS, 3)]
    assert state.fact(OPEN_FACT).visibility == Visibility.public()
    assert dropped(diagnostics) == [("added_facts", 0, DropCause.DUPLICATE, None)]


def test_a_known_fact_keeps_its_old_entry() -> None:
    state, _, diagnostics = approve(
        TurnChangeCandidate(
            knowledge=(
                CandidateKnowledge("e3", fact_handle="f2"),
                CandidateKnowledge("e2", fact_handle="f1"),
                CandidateKnowledge("e2", fact_handle="f1"),
            )
        )
    )

    assert knows(state, SECRET_FACT) == [(LIO, 1)]
    assert knows(state, OPEN_FACT) == [(JONAS, 3)]
    assert dropped(diagnostics) == [
        ("knowledge", 0, DropCause.DUPLICATE, None),
        ("knowledge", 2, DropCause.DUPLICATE, None),
    ]


def test_an_unusable_entry_is_dropped_alone_and_the_fact_stays() -> None:
    state, _, diagnostics = approve(
        TurnChangeCandidate(
            added_facts=(CandidateFact("Jonas schuldet Geld.", "e2", secret=True),),
            knowledge=(
                CandidateKnowledge("Unbekannte", added_fact=0),
                CandidateKnowledge("e4", added_fact=0),
                CandidateKnowledge("e2", added_fact=0),
                CandidateKnowledge("e2", fact_handle="f9"),
                CandidateKnowledge("e2", added_fact=7),
            ),
        )
    )

    fact = new_fact(state)
    assert knows(state, fact.id) == [(JONAS, 3)]
    assert dropped(diagnostics) == [
        ("knowledge", 0, DropCause.UNKNOWN_REFERENCE, InvariantCode.ENTITY_UNKNOWN),
        ("knowledge", 1, DropCause.INVARIANT, InvariantCode.KNOWLEDGE_ACTOR_INVALID),
        ("knowledge", 3, DropCause.UNKNOWN_REFERENCE, InvariantCode.FACT_UNKNOWN),
        ("knowledge", 4, DropCause.UNKNOWN_REFERENCE, InvariantCode.FACT_UNKNOWN),
    ]


def test_knowledge_falls_with_its_fact() -> None:
    state, _, diagnostics = approve(
        TurnChangeCandidate(
            added_facts=(
                CandidateFact("Jonas seufzt.", "e2", lifetime=CandidateLifetime.MOMENTARY),
            ),
            removed_facts=(CandidateRemoval("f2"),),
            knowledge=(
                CandidateKnowledge("e2", added_fact=0),
                CandidateKnowledge("e1", fact_handle="f2"),
            ),
        )
    )

    assert state.knowledge == ()
    assert dropped(diagnostics) == [
        ("added_facts", 0, DropCause.INVARIANT, InvariantCode.MOMENTARY_FACT),
        ("knowledge", 0, DropCause.DEPENDENCY, None),
        ("knowledge", 1, DropCause.INVARIANT, InvariantCode.FACT_UNKNOWN),
    ]


def test_knowledge_of_a_redirected_figure_goes_to_the_existing_one() -> None:
    state, _, _ = approve(
        TurnChangeCandidate(
            new_entities=(CandidateEntity("n1", EntityKind.CHARACTER, "Jonas"),),
            added_facts=(CandidateFact("Er kann lesen.", "n1", secret=True),),
            knowledge=(CandidateKnowledge("n1", added_fact=0),),
        )
    )

    assert knows(state, new_fact(state).id) == [(JONAS, 3)]


def test_knowledge_of_a_new_figure_and_of_a_dropped_one() -> None:
    state, _, diagnostics = approve(
        TurnChangeCandidate(
            new_entities=(
                CandidateEntity("n1", EntityKind.CHARACTER, "Tessa"),
                CandidateEntity("e1", EntityKind.CHARACTER, "Wirt"),
            ),
            knowledge=(
                CandidateKnowledge("n1", fact_handle="f1"),
                CandidateKnowledge("e1", fact_handle="f1"),
            ),
        )
    )

    (tessa,) = [e for e in state.entities if e.label == "Tessa"]
    assert (tessa.id, 3) in knows(state, OPEN_FACT)
    assert ("knowledge", 1, DropCause.DEPENDENCY, None) in dropped(diagnostics)


def test_dropped_knowledge_is_counted_and_logged_without_model_text() -> None:
    _, _, diagnostics = approve(
        TurnChangeCandidate(
            knowledge=(CandidateKnowledge("GeheimerName", fact_handle="f1"),)
        )
    )

    (summary,) = [
        e for e in diagnostics.recorded if isinstance(e, ProposalPartiallyApproved)
    ]
    assert (summary.approved, summary.dropped) == (0, 1)
    assert "GeheimerName" not in repr(diagnostics.recorded)


def forgets(*entries) -> TurnChangeCandidate:
    return TurnChangeCandidate(
        forgotten_knowledge=tuple(
            CandidateKnowledge(knower, fact_handle=fact) for knower, fact in entries
        )
    )


def entries(state: WorldState, fact_id) -> list[tuple[object, int, int | None]]:
    return [
        (
            entry.actor_id,
            entry.learned_at.value,
            None if entry.forgotten_at is None else entry.forgotten_at.value,
        )
        for entry in state.knowledge
        if entry.fact_id == fact_id
    ]


def test_forgetting_keeps_the_entry_marked_with_the_turn() -> None:
    state, approved, diagnostics = approve(forgets(("e3", "f2")))

    assert entries(state, SECRET_FACT) == [(LIO, 1, 3)]
    assert state.fact(SECRET_FACT).visibility == Visibility.director_only()
    kinds = [type(item.operation) for item in approved.operations]
    assert kinds == [ForgetKnowledge, SetFactVisibility]
    assert dropped(diagnostics) == []


def test_forgetting_what_is_not_known_drops_that_proposal_only() -> None:
    state, _, diagnostics = approve(
        forgets(("e2", "f2"), ("e3", "f2"), ("e3", "f2"))
    )

    assert entries(state, SECRET_FACT) == [(LIO, 1, 3)]
    assert dropped(diagnostics) == [
        (
            "forgotten_knowledge",
            0,
            DropCause.INVARIANT,
            InvariantCode.KNOWLEDGE_NOT_KNOWN,
        ),
        (
            "forgotten_knowledge",
            2,
            DropCause.INVARIANT,
            InvariantCode.KNOWLEDGE_NOT_KNOWN,
        ),
    ]


def test_forgetting_what_was_forgotten_before_is_dropped() -> None:
    before, _, _ = approve(forgets(("e3", "f2")))

    state, approved, diagnostics = approve(
        forgets(("e3", "f2")), sequence=5, before=before
    )

    assert approved.operations == ()
    assert entries(state, SECRET_FACT) == [(LIO, 1, 3)]
    assert dropped(diagnostics)[0][3] == InvariantCode.KNOWLEDGE_NOT_KNOWN


def test_learning_and_forgetting_the_same_fact_drops_both() -> None:
    state, approved, diagnostics = approve(
        TurnChangeCandidate(
            knowledge=(
                CandidateKnowledge("e3", fact_handle="f2"),
                CandidateKnowledge("e2", fact_handle="f1"),
                CandidateKnowledge("e1", fact_handle="f1"),
            ),
            forgotten_knowledge=(
                CandidateKnowledge("e3", fact_handle="f2"),
                CandidateKnowledge("e2", fact_handle="f1"),
            ),
        )
    )

    assert entries(state, SECRET_FACT) == [(LIO, 1, None)]
    assert entries(state, OPEN_FACT) == [(MIRA, 3, None)]
    assert dropped(diagnostics) == [
        ("knowledge", 0, DropCause.CONFLICT, None),
        ("knowledge", 1, DropCause.CONFLICT, None),
        ("forgotten_knowledge", 0, DropCause.CONFLICT, None),
        ("forgotten_knowledge", 1, DropCause.CONFLICT, None),
    ]


def test_learning_a_forgotten_fact_again_counts_from_the_new_turn() -> None:
    before, _, _ = approve(forgets(("e3", "f2")))

    state, _, diagnostics = approve(
        TurnChangeCandidate(knowledge=(CandidateKnowledge("e3", fact_handle="f2"),)),
        sequence=5,
        before=before,
    )

    assert entries(state, SECRET_FACT) == [(LIO, 5, None)]
    assert state.fact(SECRET_FACT).visibility == Visibility.actor_known(LIO)
    assert dropped(diagnostics) == []


def test_the_visibility_follows_those_who_still_know_a_secret() -> None:
    before, _, _ = approve(
        TurnChangeCandidate(
            knowledge=(
                CandidateKnowledge("e1", fact_handle="f2"),
                CandidateKnowledge("e2", fact_handle="f2"),
            )
        )
    )
    assert before.fact(SECRET_FACT).visibility == Visibility.player_known()

    state, _, _ = approve(forgets(("e1", "f2"), ("e3", "f2")), before=before)

    assert state.fact(SECRET_FACT).visibility == Visibility.actor_known(JONAS)


def test_a_public_fact_stays_public_when_forgotten_and_stays_in_the_world() -> None:
    before, _, _ = approve(
        TurnChangeCandidate(knowledge=(CandidateKnowledge("e2", fact_handle="f1"),))
    )

    state, approved, _ = approve(forgets(("e2", "f1")), before=before)

    assert state.fact(OPEN_FACT).visibility == Visibility.public()
    assert [type(item.operation) for item in approved.operations] == [ForgetKnowledge]


def test_an_unknown_figure_or_fact_is_dropped_without_model_text() -> None:
    _, approved, diagnostics = approve(
        forgets(("GeheimerName", "f2"), ("e3", "f9"), ("e4", "f2"))
    )

    assert approved.operations == ()
    assert dropped(diagnostics) == [
        (
            "forgotten_knowledge",
            0,
            DropCause.UNKNOWN_REFERENCE,
            InvariantCode.ENTITY_UNKNOWN,
        ),
        (
            "forgotten_knowledge",
            1,
            DropCause.UNKNOWN_REFERENCE,
            InvariantCode.FACT_UNKNOWN,
        ),
        (
            "forgotten_knowledge",
            2,
            DropCause.INVARIANT,
            InvariantCode.KNOWLEDGE_NOT_KNOWN,
        ),
    ]
    assert "GeheimerName" not in repr(diagnostics.recorded)
