"""A new item only spoken of, without whereabouts, is not stored (STORY-024)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from story_game.application.diagnostics import DropCause
from story_game.application.llm import CandidateFact
from tests.application.whereabouts_world import Run, new_item, possesses, proposal

BREAD = "Brot"
GONE = ("new_entities", 0, DropCause.ONLY_MENTIONED)


def run(narration: str, *, evidence: str | None = None, label=BREAD, aliases=(), **more):
    item = new_item("n1", label, aliases=aliases, evidence=evidence)
    return Run(proposal(new_entities=(item,), **more), narration=narration)


@pytest.mark.parametrize(
    "narration",
    [
        "Jorin sagt: „Ich bringe dir Brot.“",
        'Jorin sagt: „Ich bringe dir Brot."',
        'Jorin sagt: "Ich bringe dir Brot."',
        "Jorin sagt: “Ich bringe dir Brot.”",
        "Jorin sagt: »Ich bringe dir Brot.«",
        "Jorin sagt: «Ich bringe dir Brot.»",
        "Jorin beginnt: „Ich bringe dir Brot\nund gehe dann.",
        "„Brot?“, fragt Jorin. „Brot gibt es morgen.“",
    ],
)
def test_what_only_direct_speech_names_is_not_stored(narration) -> None:
    result = run(narration)

    assert result.dropped == [GONE]
    assert BREAD not in result.active()


@pytest.mark.parametrize(
    "narration",
    [
        "Auf dem Tresen liegt Brot. „Brot?“, fragt Jorin.",
        "Jorin sagt: 'Ich bringe dir Brot.'",
        "Jorin sagt: „Morgen.“\nDas Brot duftet.",
        "Jorin schweigt.",
        "Jorin sagt: „Brote backe ich nicht.“",
    ],
)
def test_what_the_narration_shows_is_stored(narration) -> None:
    assert run(narration).dropped == []


def test_the_quote_of_the_item_decides_before_its_name() -> None:
    narration = "Er stellt es hin. „Das Brot ist für dich“, sagt er."

    assert run(narration, evidence="Er stellt es hin.").dropped == []
    assert run(narration, evidence="„Das Brot ist für dich“").dropped == [GONE]
    assert run(narration, evidence="das brot  ist für dich").dropped == [GONE]


def test_an_evidence_that_only_partly_lies_in_speech_is_not_spoken() -> None:
    narration = "„Nimm das Brot“, sagt er und reicht es ihr."

    assert run(narration, evidence="Nimm das Brot“, sagt er").dropped == []


def test_an_evidence_that_is_not_in_the_narration_leaves_it_to_the_name() -> None:
    narration = "„Morgen gibt es Brot.“"

    assert run(narration, evidence="Er holt Brot.").dropped == [GONE]


def test_an_alias_counts_like_the_name() -> None:
    result = run("„Ein Laib kostet viel.“", label="Brotlaib", aliases=("Laib",))

    assert result.dropped == [GONE]


def test_an_item_with_a_whereabouts_stays() -> None:
    result = run("„Ich gebe dir Brot.“", added=(possesses("e1", "n1"),))

    assert result.dropped == []


def test_what_depends_on_the_item_falls_with_it() -> None:
    result = run(
        "„Ich bringe dir Brot.“",
        added_facts=(CandidateFact("Es ist frisch.", "n1"),),
    )

    assert [drop[:2] for drop in result.dropped] == [
        ("new_entities", 0),
        ("added_facts", 0),
    ]


def test_without_narration_or_rule_nothing_is_checked() -> None:
    item = proposal(new_entities=(new_item("n1", BREAD),))

    assert Run(item).dropped == []
    assert Run(item, narration="„Brot.“", only_mentioned=None).dropped == []


def test_no_text_reaches_the_log() -> None:
    result = run("„Ich bringe dir Brot.“")

    events = [e.log_fields() for e in result.diagnostics.recorded if hasattr(e, "log_fields")]
    assert "Brot" not in repr(events)
