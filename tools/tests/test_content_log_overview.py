from __future__ import annotations

from tools.content_log_overview import (
    build_overview,
    display_name,
    filter_overview,
)


def at(minute: int, second: int = 0) -> str:
    return f"2026-12-18T10:{minute:02d}:{second:02d}+00:00"


def content(event: str, ts: str, **fields: object) -> dict[str, object]:
    return {"event": event, "level": "DEBUG", "timestamp": ts, "run_id": "run1",
            "input_id": "in1"} | fields


def request(call_id: str, ts: str, schema: str | None, **fields: object) -> dict[str, object]:
    payload: dict[str, object] = {"model": "m", "messages": []}
    if schema:
        payload["response_format"] = {"type": "json_schema", "json_schema": {"name": schema}}
    return content("openai_compatible.request", ts, call_id=call_id, payload=payload, **fields)


def response(call_id: str, ts: str, status: int = 200, **fields: object) -> dict[str, object]:
    return content("openai_compatible.raw_response", ts, call_id=call_id, status_code=status,
                   body="{}", **fields)


def llm_call(call_id: str, ts: str, **fields: object) -> dict[str, object]:
    return {"event": "llm.call", "timestamp": ts, "run_id": "run1", "input_id": "in1",
            "call_id": call_id, "result": "ok", "error_kind": None, "http_status": 200,
            "finish_reason": "stop"} | fields


CONTENT = [
    content("select_story_turn_context.request", at(0)),                       # 0
    content("generate_story.request", at(0, 1)),                               # 1
    request("a", at(0, 2), "story_generation"),                                # 2
    response("a", at(1, 0)),                                                   # 3
    content("generate_story.result", at(1, 1)),                                # 4
    request("b", at(1, 2), "turn_changes"),                                    # 5
    response("b", at(3, 2)),                                                   # 6
    content("select_story_turn_context.request", at(9, 14)),                   # 7 (retry)
    request("c", at(9, 20), "turn_changes"),                                   # 8 (no answer)
    {"event": "generate_initial_story_state.call", "timestamp": at(20),
     "request_id": "req1"},                                                    # 9
    {"event": "openai_compatible.request", "timestamp": at(20, 1), "request_id": "req1",
     "call_id": "d",
     "payload": {"response_format": {"json_schema": {"name": "story_initialization"}}}},
    {"event": "openai_compatible.raw_response", "timestamp": at(20, 3), "request_id": "req1",
     "call_id": "d", "status_code": 400, "body": "{}"},                       # 11
]

LOG = [
    llm_call("a", at(1, 0), call_type="story_generation", duration_ms=58000, prompt_tokens=900,
             completion_tokens=120, reasoning_tokens=60),
    llm_call("b", at(3, 2), call_type="turn_changes", duration_ms=120000, result="error",
             error_kind="incomplete", finish_reason="length", prompt_tokens=1000,
             completion_tokens=1600),
    {"event": "model_call_failed", "timestamp": at(3, 3), "run_id": "run1", "input_id": "in1",
     "task": "extract_story_turn_changes", "error_kind": "incomplete"},
    {"event": "proposal_rejected", "timestamp": at(9, 40), "run_id": "run1", "input_id": "in1",
     "code": "link_self_reference", "area": "added_links", "index": 2},
    {"event": "proposal_item_dropped", "timestamp": at(9, 41), "run_id": "run1",
     "input_id": "in1", "area": "added_links"},
    {"event": "llm.call", "timestamp": at(20, 3), "request_id": "req1", "call_id": "d",
     "call_type": "story_initialization", "result": "error", "error_kind": "bad_request",
     "http_status": 400, "finish_reason": None, "duration_ms": 2000},
]

ANALYSIS = [
    {"event": "play_story_turn.start", "timestamp": at(0), "run_id": "run1", "input_id": "in1"},
    {"event": "play_story_turn.start", "timestamp": at(9, 14), "run_id": "run1",
     "input_id": "in1"},
    {"event": "llm.reasoning_shape", "timestamp": at(3, 2), "call_id": "b",
     "quarters": [{"repeated_share": 0.0}, {"repeated_share": 0.1}, {"repeated_share": 0.5},
                  {"repeated_share": 0.9}],
     "schema_keys": {"a": 5, "b": 3, "c": 1, "d": 9}},
]


def overview() -> list[dict]:
    return build_overview(CONTENT, LOG, ANALYSIS)


def calls_in(attempt: dict) -> list[dict]:
    return [i for i in attempt["items"] if i["type"] == "call"]


def test_groups_by_input_and_request_with_attempts() -> None:
    groups = overview()
    assert [g["key"] for g in groups] == ["in1", "req1"]
    assert [g["kind"] for g in groups] == ["input", "request"]
    assert [(a["number"], a["total"]) for a in groups[0]["attempts"]] == [(1, 2), (2, 2)]
    assert len(groups[1]["attempts"]) == 1


def test_request_and_response_become_one_call_row() -> None:
    first = overview()[0]["attempts"][0]
    calls = calls_in(first)
    assert [c["call_id"] for c in calls] == ["a", "b"]
    call = calls[0]
    assert (call["request_index"], call["response_index"]) == (2, 3)
    assert call["label"] == "Story erzeugen"
    assert call["duration_s"] == 58
    assert call["tokens"] == "900 → 120 (davon Denken 60)"
    assert call["status"] == "ok"
    steps = [i["event"] for i in first["items"] if i["type"] == "step"]
    assert "openai_compatible.request" not in steps
    assert "openai_compatible.raw_response" not in steps


def test_status_from_llm_call_incomplete_marks_attempt_failed() -> None:
    first, second = overview()[0]["attempts"]
    broken = calls_in(first)[1]
    assert broken["status"] == "error" and broken["failed"] is True
    assert broken["badge"] == "Limit erreicht"
    assert first["status"] == "failed"
    assert first["label"] == "Extraktion abgebrochen (Limit)"
    assert any("Denken" in line and "50 %" in line for line in broken["info"])
    assert second["status"] == "running"


def test_http_400_status_and_missing_answer() -> None:
    groups = overview()
    call = calls_in(groups[1]["attempts"][0])[0]
    assert call["label"] == "Spielstart: Story"
    assert call["badge"] == "HTTP 400" and call["failed"] is True
    pending = calls_in(groups[0]["attempts"][1])[0]
    assert pending["status"] == "running" and pending["badge"] == "läuft"
    # A later entry in the same attempt shows that the call will never be answered.
    later = CONTENT[:9] + [content("generate_story.result", at(9, 50))]
    stale = calls_in(build_overview(later, [], [])[0]["attempts"][1])[0]
    assert stale["status"] == "noresponse" and stale["badge"] == "keine Antwort"


def test_hints_from_rejected_and_dropped() -> None:
    first, second = overview()[0]["attempts"]
    hints = " | ".join(second["hints"])
    assert "link_self_reference" in hints and "added_links" in hints
    assert "verworfen" in hints
    assert any("extract_story_turn_changes" in h for h in first["hints"])


def test_pause_and_duration_only_where_time_passes() -> None:
    first, second = overview()[0]["attempts"]
    assert first["duration_s"] == 182
    assert first["pause_s"] is None
    assert second["pause_s"] == 372  # 10:03:02 -> 10:09:14
    assert all("time_delta" not in item for item in first["items"])


def test_missing_extra_files_still_build() -> None:
    groups = build_overview(CONTENT, [], [])
    attempts = groups[0]["attempts"]
    assert [a["total"] for a in attempts] == [2, 2]
    call = calls_in(attempts[0])[0]
    assert call["label"] == "Story erzeugen" and call["status"] == "ok"
    assert call["duration_s"] == 58  # from request and response timestamps


def test_attempts_from_analysis_when_content_has_no_start() -> None:
    entries = [e for e in CONTENT if e["event"] != "select_story_turn_context.request"]
    groups = build_overview(entries, [], ANALYSIS)
    assert [(a["number"], a["total"]) for a in groups[0]["attempts"]] == [(1, 2), (2, 2)]


def test_done_marker_and_only_failures_filter() -> None:
    done = ANALYSIS + [{"event": "play_story_turn.done", "timestamp": at(9, 50),
                        "run_id": "run1", "input_id": "in1"}]
    assert build_overview(CONTENT, LOG, done)[0]["attempts"][1]["status"] == "done"

    failed = filter_overview(overview(), only_failures=True)
    assert [g["key"] for g in failed] == ["in1", "req1"]
    assert [a["number"] for a in failed[0]["attempts"]] == [1]
    assert [i["call_id"] for i in failed[0]["attempts"][0]["items"]] == ["b"]


def test_filter_by_matching_entries_prunes_empty_groups() -> None:
    result = filter_overview(overview(), matching={5, 6})
    assert [g["key"] for g in result] == ["in1"]
    assert [a["number"] for a in result[0]["attempts"]] == [1]
    assert [i["call_id"] for i in result[0]["attempts"][0]["items"]] == ["b"]


def test_display_names() -> None:
    assert display_name("select_story_turn_context.request") == ("Kontext wählen", "request")
    assert display_name("extract_story_turn_changes.result") == ("Extraktion", "result")
    assert display_name("approve_story_turn_changes.approved")[0] == "Freigabe"
    assert display_name("summarize_story.result")[0] == "Zusammenfassung"
    assert display_name("generate_initial_story_state.call")[0] == "Spielstart: Story"
    assert display_name("extract_initial_world_state.candidate")[0] == "Spielstart: Welt"
    assert display_name("generate_scene_image.render")[0] == "Szenenbild"
    assert display_name("brand_new.thing") == ("brand_new.thing", "")


def test_dropped_items_are_listed_per_attempt_with_rule_position_reason_and_text() -> None:
    texts = [
        content("approve_story_turn_changes.dropped", at(9, 41), content_id="c1",
                area="added_links", index=1, reason="Nur Akteure können Gegenstände besitzen",
                item={"source_ref": "e4", "target_ref": "ne1", "kind": "possesses",
                      "quantity": None, "description": ""}),
        content("approve_story_turn_changes.dropped", at(9, 41), content_id="c2",
                area="added_facts", index=0, reason=None,
                item={"statement": "Der Wald ist dunkel.", "subject_ref": "wald"}),
    ]
    log = [
        {"event": "proposal_item_dropped", "timestamp": at(9, 41), "run_id": "run1",
         "input_id": "in1", "area": "added_links", "index": 1, "cause": "invariant",
         "code": "possesses_source_not_actor", "content_id": "c1"},
        {"event": "proposal_item_dropped", "timestamp": at(9, 41), "run_id": "run1",
         "input_id": "in1", "area": "added_facts", "index": 0, "cause": "dependency",
         "dependency_area": "new_entities", "dependency_index": 0, "content_id": "c2"},
        {"event": "proposal_partially_approved", "timestamp": at(9, 41), "run_id": "run1",
         "input_id": "in1", "approved": 3, "dropped": 2},
    ]

    attempts = build_overview([*CONTENT, *texts], log, ANALYSIS)[0]["attempts"]

    dropped = attempts[1]["dropped"]
    assert [(d["area"], d["index"], d["code"]) for d in dropped] == [
        ("added_links", 1, "possesses_source_not_actor"),
        ("added_facts", 0, ""),
    ]
    assert dropped[0]["reason"] == "Regel verletzt: Nur Akteure können Gegenstände besitzen"
    assert "source_ref: e4" in dropped[0]["text"] and "kind: possesses" in dropped[0]["text"]
    assert dropped[1]["reason"] == "hängt an einem verworfenen Eintrag"
    assert dropped[1]["dependency"] == "new_entities 0"
    assert dropped[1]["text"].startswith("statement: Der Wald ist dunkel.")
    assert attempts[0]["dropped"] == []


def test_a_dropped_item_without_a_content_entry_still_shows_rule_and_position() -> None:
    attempts = overview()[0]["attempts"]

    (row,) = attempts[1]["dropped"]
    assert (row["area"], row["code"], row["text"]) == ("added_links", "", "")


def test_cleaned_items_show_as_a_hint_with_cause_and_count() -> None:
    log = [
        *LOG,
        {"event": "proposal_item_cleaned", "timestamp": at(9, 41), "run_id": "run1",
         "input_id": "in1", "area": "entity_updates", "index": 0,
         "cause": "momentary_condition", "count": 2},
        {"event": "proposal_item_cleaned", "timestamp": at(9, 41), "run_id": "run1",
         "input_id": "in1", "area": "entity_updates", "index": 1,
         "cause": "unknown_condition", "count": 1},
    ]

    hints = build_overview(CONTENT, log, ANALYSIS)[0]["attempts"][1]["hints"]

    assert "Einträge bereinigt: momentaner Zustand ×2, unbekannter beendeter Zustand ×1" in hints


def _derivation(request_id: str, schema: str) -> list[dict[str, object]]:
    return [
        {"event": "openai_compatible.request", "timestamp": at(30),
         "request_id": request_id, "call_id": f"{request_id}-s",
         "payload": {"response_format": {"json_schema": {"name": schema}}}},
        {"event": "derive_main_quest.call", "timestamp": at(30, 1),
         "request_id": request_id},
        {"event": "openai_compatible.request", "timestamp": at(30, 2),
         "request_id": request_id, "call_id": f"{request_id}-q",
         "payload": {"response_format": {"json_schema": {"name": "main_quest_next"}}}},
    ]


def test_the_quest_call_of_a_game_start_belongs_to_the_start() -> None:
    (group,) = build_overview(_derivation("start1", "story_initialization"), [], [])

    labels = [item["label"] for item in group["attempts"][0]["items"]]

    assert labels == ["Spielstart: Story", "Spielstart: Hauptquest", "Spielstart: Hauptquest"]


def test_a_quest_proposed_in_a_running_game_stays_the_next_one() -> None:
    (group,) = build_overview(_derivation("game1", "turn_changes"), [], [])

    labels = [item["label"] for item in group["attempts"][0]["items"]]

    assert labels[1:] == ["Nächste Hauptquest", "Nächste Hauptquest"]
