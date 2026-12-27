from __future__ import annotations

from dataclasses import replace

from story_game.application import Success
from story_game.application.diagnostics import (
    DropCause,
    ProposalApproved,
    ProposalItemDropped,
    ProposalOrigin,
)
from story_game.application.initialization_models import ProposedMainQuest
from story_game.application.llm import MainQuestOutcome, TurnChangeCandidate
from story_game.application.main_quest.models import MainQuestCandidate, MainQuestEnd
from story_game.application.world_approval.approve_goals import (
    ApproveGoals,
    ApproveGoalsRequest,
)
from story_game.application.world_approval.approve_world_changes import (
    ApproveWorldChangesRequest,
)
from story_game.application.world_approval.build_approve_world_changes import (
    build_approve_world_changes,
)
from story_game.domain import (
    AddGoal,
    Goal,
    GoalKind,
    GoalStatus,
    InvariantCode,
    StorySequence,
    UpdateGoal,
)
from tests.application import turn_context_world as w
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.ids import sid

QUEST = w.goals()[0]
NEXT = ProposedMainQuest("Den Verräter finden", "Wer Bertram bezahlt, ist bekannt.")


def world(*goals):
    return replace(w.world(), goals=goals)


def end(quote="Du stehst im Geheimgang.", outcome=MainQuestOutcome.COMPLETED):
    return MainQuestEnd(QUEST.id, outcome, quote)


def approve(candidate, goals=(QUEST,), diagnostics=None):
    result = ApproveGoals(
        lambda: sid("new-goal"), diagnostics or FakeDiagnosticsLog()
    ).apply(
        ApproveGoalsRequest(
            world(*goals), candidate, ProposalOrigin.TURN, StorySequence(3)
        )
    )
    assert isinstance(result, Success)
    return result.data


def operations(data):
    return [item.operation for item in data.operations]


def test_an_end_with_a_quote_ends_the_quest_in_this_turn() -> None:
    data = approve(MainQuestCandidate(end(outcome=MainQuestOutcome.FAILED)))

    assert operations(data) == [
        UpdateGoal(replace(QUEST, status=GoalStatus.FAILED, ended_at=StorySequence(3)))
    ]
    assert data.operations[0].evidence == "Du stehst im Geheimgang."
    assert (data.proposed, data.dropped) == (1, ())


def test_an_end_without_a_quote_is_dropped_and_reported() -> None:
    diagnostics = FakeDiagnosticsLog()

    data = approve(MainQuestCandidate(end(quote=None)), diagnostics=diagnostics)

    assert data.operations == ()
    (dropped,) = data.dropped
    assert (dropped.area, dropped.index, dropped.cause, dropped.code) == (
        "main_quest_end",
        0,
        DropCause.INVARIANT,
        InvariantCode.GOAL_END_WITHOUT_QUOTE,
    )
    (event,) = diagnostics.recorded
    assert isinstance(event, ProposalItemDropped)
    assert event.code is InvariantCode.GOAL_END_WITHOUT_QUOTE


def test_the_next_quest_belongs_to_every_player_character() -> None:
    data = approve(MainQuestCandidate(end(), NEXT))

    added = operations(data)[1]
    assert added == AddGoal(
        Goal(
            sid("new-goal"),
            GoalKind.MAIN,
            NEXT.title,
            NEXT.description,
            GoalStatus.OPEN,
            (w.MAREN, w.ALMA, w.BRUDER),
            started_at=StorySequence(3),
        )
    )


def test_the_next_quest_is_added_to_a_run_without_an_open_one() -> None:
    data = approve(MainQuestCandidate(next=NEXT), goals=(w.goals()[2],))

    assert [type(item) for item in operations(data)] == [AddGoal]


def test_no_next_quest_while_one_stays_open() -> None:
    data = approve(MainQuestCandidate(end(quote=None), NEXT))

    assert data.operations == ()
    assert [item.code for item in data.dropped] == [
        InvariantCode.GOAL_END_WITHOUT_QUOTE,
        InvariantCode.GOAL_MAIN_ALREADY_OPEN,
    ]


def test_an_end_of_a_quest_that_is_not_open_is_dropped() -> None:
    ended = w.goals()[1]
    stale = MainQuestEnd(ended.id, MainQuestOutcome.COMPLETED, "Ja.")

    data = approve(MainQuestCandidate(stale), goals=(ended,))

    assert data.operations == ()
    assert data.proposed == 1 and len(data.dropped) == 1


def _funnel(candidate, main_quest, sequence=StorySequence(3), diagnostics=None):
    return build_approve_world_changes(
        diagnostics=diagnostics or FakeDiagnosticsLog()
    ).apply(
        ApproveWorldChangesRequest(
            world=world(QUEST),
            candidate=candidate,
            origin=ProposalOrigin.TURN,
            sequence=sequence,
            main_quest=main_quest,
        )
    ).data


def test_the_goals_follow_every_other_change_and_count_as_items() -> None:
    diagnostics = FakeDiagnosticsLog()
    from story_game.application.llm import CandidateFact

    data = _funnel(
        TurnChangeCandidate(added_facts=(CandidateFact("Der Gang ist offen."),)),
        MainQuestCandidate(end(), NEXT),
        diagnostics=diagnostics,
    )

    assert [type(item.operation).__name__ for item in data.operations] == [
        "AddFact",
        "UpdateGoal",
        "AddGoal",
    ]
    approved = next(e for e in diagnostics.recorded if isinstance(e, ProposalApproved))
    assert (approved.approved, approved.dropped) == (3, 0)


def test_a_dropped_end_shows_in_the_result_and_the_counts() -> None:
    diagnostics = FakeDiagnosticsLog()

    data = _funnel(
        TurnChangeCandidate(),
        MainQuestCandidate(end(quote=None)),
        diagnostics=diagnostics,
    )

    assert [item.area for item in data.dropped] == ["main_quest_end"]
    approved = next(e for e in diagnostics.recorded if isinstance(e, ProposalApproved))
    assert (approved.approved, approved.dropped) == (0, 1)
    assert any(
        e.log_name() == "proposal_partially_approved" for e in diagnostics.recorded
    )


def test_without_a_candidate_no_goal_changes() -> None:
    data = _funnel(TurnChangeCandidate(), None)

    assert data.operations == () and data.dropped == ()
