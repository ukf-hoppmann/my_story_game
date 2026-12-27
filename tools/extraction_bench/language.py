"""Textfreie Näherung, ob die frei formulierten Texte eines Vorschlags englisch sind.

Englisch sieht ein Text aus, wenn er eines der eindeutig englischen
Funktionswörter enthält. Wörter, die es auch im Deutschen gibt (in, an, am,
war, was, die, hat, so, her, man …), fehlen absichtlich. Einzelne englische
Wörter ohne Funktionswort erkennt das nicht. Belege (``evidence``) sind Zitate
und zählen nicht, ebenso feste Antwortwörter wie das Geschlecht.
"""

from __future__ import annotations

import re
from collections.abc import Iterator

from story_game.application.llm import CandidateProfile, TurnChangeCandidate
from story_game.domain import PROFILE_TEXT_FIELDS

ENGLISH_WORDS = frozenset(
    """the and of with is are were from into that this these those they them their
    his she has have had not for to by on which who whose been being its about
    there without between because while but be you your my our we""".split()
)


def looks_english(text: str) -> bool:
    return not ENGLISH_WORDS.isdisjoint(re.findall(r"[a-zäöüß']+", text.lower()))


def _profile(profile: CandidateProfile | None) -> Iterator[str]:
    if profile is not None:
        yield from (getattr(profile, name) for name in PROFILE_TEXT_FIELDS)


def free_texts(candidate: TurnChangeCandidate) -> Iterator[str]:
    for entity in candidate.new_entities:
        yield from (entity.label, entity.description, *entity.aliases)
        yield from (condition.name for condition in entity.conditions)
        yield from _profile(entity.profile)
    for update in candidate.entity_updates:
        yield from (update.new_name, *(update.aliases or ()), *update.ended_conditions)
        yield from (condition.name for condition in update.new_conditions)
        yield from _profile(update.profile)
    yield from (link.description for link in candidate.added_links)
    yield from (fact.statement for fact in candidate.added_facts)


def count_english(candidate: TurnChangeCandidate) -> dict[str, int]:
    texts = [text for text in free_texts(candidate) if text.strip()]
    return {"texts": len(texts), "english": sum(1 for text in texts if looks_english(text))}
