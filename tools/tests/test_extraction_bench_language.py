"""Kennzahl „englische Texte“: textfreie Zählung je Lauf und Zeile im Report."""

from __future__ import annotations

import json
from pathlib import Path

from story_game.application.llm import (
    CandidateCondition,
    CandidateEntity,
    CandidateEntityUpdate,
    CandidateFact,
    CandidateLifetime,
    CandidateLink,
    CandidateProfile,
    TurnChangeCandidate,
)
from story_game.domain import EntityKind, Gender, RelationKind

from tools.extraction_bench.language import count_english
from tools.extraction_bench.report import render
from tools.tests import extraction_bench_support as s
from tools.tests.test_extraction_bench import run_once


def candidate(**areas) -> TurnChangeCandidate:
    empty = {
        name: ()
        for name in (
            "new_entities", "entity_updates", "added_links", "removed_links",
            "added_facts", "removed_facts", "deactivated_entities", "scene",
        )
    }
    return TurnChangeCandidate(**{**empty, **areas})


def test_every_free_text_is_counted_and_english_ones_are_recognised() -> None:
    entity = CandidateEntity(
        "ne1", EntityKind.CHARACTER, "The old man", "Ein Mann mit Hut.",
        (CandidateCondition("sleeping on the bench", CandidateLifetime.PERMANENT),),
        ("der Alte",), "evidence with the words", None, None,
        CandidateProfile(gender=Gender.MALE, traits="kind to strangers"),
    )
    update = CandidateEntityUpdate("e1", (), ("Fieber",), ("Wirtin",), "x", None, "Marte")
    link = CandidateLink("e1", "ne1", RelationKind.KNOWS, None, "", "the evidence")
    fact = CandidateFact("Maren owes the innkeeper money.", "e1", "the quote", CandidateLifetime.PERMANENT)

    result = count_english(
        candidate(new_entities=(entity,), entity_updates=(update,), added_links=(link,), added_facts=(fact,))
    )

    # Label, Beschreibung, Zustand, Alias, Charakterzug; Name, Alias, beendeter Zustand; Fakt.
    # Leere Texte, Belege und das feste Wort des Geschlechts zählen nicht.
    assert result == {"texts": 9, "english": 4}


def test_german_words_that_look_english_are_not_counted() -> None:
    fact = CandidateFact(
        "Er war in der Stadt, an die sie so oft am Abend dachte; man hat her gesehen, was die Frau hat.",
        None, None, CandidateLifetime.PERMANENT,
    )

    assert count_english(candidate(added_facts=(fact,))) == {"texts": 1, "english": 0}


def test_the_german_noun_not_does_not_count_as_english() -> None:
    fact = CandidateFact("Das Dorf ist in Not.", None, None, CandidateLifetime.PERMANENT)

    assert count_english(candidate(added_facts=(fact,))) == {"texts": 1, "english": 0}


def test_bench_lines_hold_only_the_numbers_and_the_report_shows_them(tmp_path: Path) -> None:
    reply = s.answer(added_facts=[
        {"statement": "Maren owes the innkeeper some money.", "subject_ref": None,
         "lifetime": "dauerhaft", "evidence": s.QUOTE},
        {"statement": "Maren schuldet dem Wirt Geld.", "subject_ref": None,
         "lifetime": "dauerhaft", "evidence": s.QUOTE},
    ])

    bench, _, _, _ = run_once(tmp_path, [reply])

    raw = bench.read_text(encoding="utf-8")
    assert "innkeeper" not in raw
    assert json.loads(raw)["result"]["language"] == {"texts": 2, "english": 1}
    assert "Englische Texte: 1 von 2" in render(bench)


def test_old_lines_without_the_count_stay_readable(tmp_path: Path) -> None:
    bench, _, _, _ = run_once(tmp_path, [s.brot_answer()])
    line = json.loads(bench.read_text(encoding="utf-8"))
    del line["result"]["language"]
    bench.write_text(json.dumps(line) + "\n", encoding="utf-8")

    assert "Englische Texte: –" in render(bench)
