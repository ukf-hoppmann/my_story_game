from __future__ import annotations

from story_game.domain import InvariantCode

from tools.content_log_glossary import (
    AREA_LABELS,
    CAUSE_HELP,
    CAUSE_LABELS,
    RULE_HELP,
    STATUS_HELP,
    rule_help,
)
from tools.content_log_overview import CLEAN_CAUSES, DROP_CAUSES


def test_every_invariant_code_has_a_german_explanation() -> None:
    missing = {c.value for c in InvariantCode} - set(RULE_HELP)
    assert not missing, f"Erklärung fehlt für: {sorted(missing)}"
    assert all(RULE_HELP[c.value].strip() for c in InvariantCode)


def test_no_stale_codes_in_the_mapping() -> None:
    # entity_unknown, link_unknown and fact_unknown are InvariantCode values too.
    assert set(RULE_HELP) <= {c.value for c in InvariantCode}


def test_unknown_code_gets_a_neutral_text() -> None:
    assert "unbekannt" in rule_help("brand_new_code").lower()
    assert rule_help("") != ""


def test_causes_and_statuses_are_explained() -> None:
    causes = {
        "invariant", "unknown_reference", "dependency", "pair", "conflict", "duplicate_name",
        "same_as", "not_a_thing", "body_part", "still_in_use", "location_without_successor", "duplicate",
        "superseded", "only_mentioned", "returned",
    }
    assert causes <= set(CAUSE_HELP)
    assert causes <= set(CAUSE_LABELS)
    assert causes <= set(DROP_CAUSES)
    assert "deactivated_entities" in AREA_LABELS
    assert {
        "handle_in_text", "followed_scene", "character_description",
        "unusable_profile_text", "profile_already_filled", "unusable_name",
        "placed_in_scene",
    } <= set(CLEAN_CAUSES)
    assert {"done", "failed", "running", "interrupted"} <= set(STATUS_HELP)


def test_the_counted_part_of_the_main_quest_has_an_area_label() -> None:
    assert AREA_LABELS["main_quest_progress"] == "Gezähltes der Hauptquest"
