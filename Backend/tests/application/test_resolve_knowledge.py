"""From a proposed knowledge entry to the figure and the fact it names."""

from __future__ import annotations

from story_game.application.diagnostics import DropCause
from story_game.application.llm import CandidateKnowledge, TurnChangeCandidate
from story_game.application.world_approval.approval_data import Drop
from story_game.application.world_approval.references import References
from story_game.application.world_approval.resolve_knowledge import (
    ResolvedKnowledge,
    ResolveKnowledge,
    ResolveKnowledgeRequest,
)
from story_game.domain import InvariantCode
from tests.ids import sid

MIRA, FACT = sid("mira"), sid("f1")


def _resolve(item: CandidateKnowledge) -> ResolvedKnowledge | Drop:
    return (
        ResolveKnowledge()
        .apply(
            ResolveKnowledgeRequest(
                item=item,
                candidate=TurnChangeCandidate(),
                references=References({"e1": MIRA}, {}, {}),
                fact_handles={"f1": FACT},
                facts={},
                drops={},
            )
        )
        .data
    )


def test_handles_become_the_figure_and_the_fact() -> None:
    found = _resolve(CandidateKnowledge("e1", fact_handle="f1"))

    assert found == ResolvedKnowledge(MIRA, FACT)


def test_an_unknown_fact_or_figure_says_why() -> None:
    fact = _resolve(CandidateKnowledge("e1", fact_handle="f9"))
    figure = _resolve(CandidateKnowledge("e9", fact_handle="f1"))

    assert isinstance(fact, Drop) and isinstance(figure, Drop)
    assert (fact.cause, fact.code) == (
        DropCause.UNKNOWN_REFERENCE,
        InvariantCode.FACT_UNKNOWN,
    )
    assert (figure.cause, figure.code) == (
        DropCause.UNKNOWN_REFERENCE,
        InvariantCode.ENTITY_UNKNOWN,
    )
