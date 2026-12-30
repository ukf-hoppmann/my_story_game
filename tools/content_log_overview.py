"""Group the debug logs into inputs, attempts and one-row model calls.

Pure functions for ``tools.content_log_web``; independent of the backend and
read-only. Three sources are combined for display only (nothing is stored):

- content file entries (``story-game.content.jsonl``): the list itself, a model
  call is its ``openai_compatible.request`` plus ``raw_response`` (same ``call_id``);
- operational log (``story-game.log``): ``llm.call`` result, ``model_call_failed``,
  ``proposal_rejected``, ``proposal_item_dropped``,
  ``proposal_item_cleaned``;
- analysis file (``story-game.debug.jsonl``): ``llm.reasoning_shape``,
  ``play_story_turn.start``/``.done``.

Every source may be empty; the overview then simply has less information.
"""

from __future__ import annotations

import json
from bisect import bisect_right
from collections import Counter
from collections.abc import Iterable, Sequence
from datetime import datetime

REQUEST = "openai_compatible.request"
RESPONSE = "openai_compatible.raw_response"
ATTEMPT_START = "select_story_turn_context.request"
NAME_EVENT = "game_run.name"  # metadata: run_id + name, written to the content file only
# "world_initialization" and "extract_initial_world_state" occur in older logs;
# today a game start extracts its world like a turn, after the story call.
START_SCHEMAS = {"story_initialization", "world_initialization"}
START_STEPS = {"generate_initial_story_state", "extract_initial_world_state"}
# The start drafts its main quest with the call a running game uses.
START_QUEST_NAME = "Spielstart: Hauptquest"
SLOW_SECONDS = 60
PAUSE_MIN_SECONDS = 5

STEP_NAMES = {
    "select_story_turn_context": "Kontext wählen",
    "generate_story": "Story erzeugen",
    "extract_story_turn_changes": "Extraktion",
    "approve_story_turn_changes": "Freigabe",
    "check_main_quest": "Hauptquest prüfen",
    "find_obsolete_entries": "Aufräumen",
    "derive_main_quest": "Nächste Hauptquest",
    "summarize_story": "Zusammenfassung",
    "generate_initial_story_state": "Spielstart: Story",
    "extract_initial_world_state": "Spielstart: Welt",
    "generate_scene_image": "Szenenbild",
}
SCHEMA_NAMES = {
    "story_generation": "Story erzeugen",
    "turn_changes": "Extraktion",
    "turn_changes_entities": "Extraktion: Entitäten",
    "turn_changes_relations": "Extraktion: Beziehungen",
    "turn_changes_facts": "Extraktion: Fakten",
    "turn_changes_entities_relations": "Extraktion: Entitäten und Beziehungen",
    "story_initialization": "Spielstart: Story",
    "world_initialization": "Spielstart: Welt",
    "main_quest_check": "Hauptquest prüfen",
    "main_quest_next": "Nächste Hauptquest",
    "world_tidy": "Aufräumen",
}
TASK_NAMES = {
    "story": "Story erzeugen",
    "story_initialization": "Spielstart: Story",
    "initial_world_extraction": "Spielstart: Welt",
    "extraction_entities": "Extraktion: Entitäten",
    "extraction_relations": "Extraktion: Beziehungen",
    "extraction_facts": "Extraktion: Fakten",
    "extraction_entities_relations": "Extraktion: Entitäten und Beziehungen",
    "main_quest_check": "Hauptquest prüfen",
    "main_quest_next": "Nächste Hauptquest",
    "world_tidy": "Aufräumen",
    **STEP_NAMES,
}

Group = dict[str, object]


def display_name(event: str) -> tuple[str, str]:
    """Readable name and the small technical remainder of an event name."""

    head, _, rest = event.partition(".")
    if head in STEP_NAMES:
        return STEP_NAMES[head], rest
    return event, ""


def parse_time(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def seconds_between(start: datetime | None, end: datetime | None) -> float | None:
    if start is None or end is None:
        return None
    return (end - start).total_seconds()


def clock(value: object) -> str:
    return value[11:19] if isinstance(value, str) and len(value) >= 19 else "?"


def _schema_name(entry: dict[str, object]) -> str | None:
    payload = entry.get("payload")
    schema = payload.get("response_format") if isinstance(payload, dict) else None
    info = schema.get("json_schema") if isinstance(schema, dict) else None
    name = info.get("name") if isinstance(info, dict) else None
    return name if isinstance(name, str) else None


def _usage_from_body(entry: dict[str, object]) -> dict[str, object]:
    body = entry.get("body")
    try:
        parsed = json.loads(body) if isinstance(body, str) else body
    except json.JSONDecodeError:
        return {}
    usage = parsed.get("usage") if isinstance(parsed, dict) else None
    return usage if isinstance(usage, dict) else {}


def _int(value: object) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _token_numbers(
    log: dict[str, object] | None, response: dict[str, object] | None
) -> tuple[int | None, int | None, int | None]:
    """Prompt, answer and thinking tokens; the operational log wins over the body."""

    source: dict[str, object] = {}
    if response is not None:
        usage = _usage_from_body(response)
        details = usage.get("completion_tokens_details")
        source = {
            "prompt_tokens": usage.get("prompt_tokens"),
            "completion_tokens": usage.get("completion_tokens"),
            "reasoning_tokens": details.get("reasoning_tokens") if isinstance(details, dict) else None,
        }
    if log is not None:
        source |= {k: log[k] for k in ("prompt_tokens", "completion_tokens", "reasoning_tokens")
                   if _int(log.get(k)) is not None}
    prompt, answer, thinking = (_int(source.get(k)) for k in
                                ("prompt_tokens", "completion_tokens", "reasoning_tokens"))
    return prompt, answer, thinking


def _tokens(log: dict[str, object] | None, response: dict[str, object] | None) -> str:
    prompt, answer, thinking = _token_numbers(log, response)
    if prompt is None and answer is None:
        return ""
    text = f"{prompt if prompt is not None else '?'} → {answer if answer is not None else '?'}"
    return f"{text} (davon Denken {thinking})" if thinking else text


def _is_limit(log: dict[str, object] | None) -> bool:
    return bool(log) and log.get("error_kind") == "incomplete" and log.get("finish_reason") == "length"


def _call_item(
    call_id: str,
    request: tuple[int, dict[str, object]],
    response: tuple[int, dict[str, object]] | None,
    log: dict[str, object] | None,
    shape: dict[str, object] | None,
) -> dict[str, object]:
    req_index, req = request
    schema = _schema_name(req)
    call_type = schema or (log.get("call_type") if log else None)
    call_type = call_type if isinstance(call_type, str) else None
    known = SCHEMA_NAMES.get(call_type or "")
    started, ended = parse_time(req.get("timestamp")), parse_time(
        response[1].get("timestamp") if response else None)
    duration_ms = _int(log.get("duration_ms")) if log else None
    duration = duration_ms / 1000 if duration_ms is not None else seconds_between(started, ended)

    http_status = _int(log.get("http_status")) if log else None
    if http_status is None and response is not None:
        http_status = _int(response[1].get("status_code"))
    errored = (log is not None and log.get("result") == "error") or (
        http_status is not None and http_status >= 400)
    if errored:
        status = "error"
        if _is_limit(log):
            badge = "Limit erreicht"
        elif http_status is not None and http_status >= 400:
            badge = f"HTTP {http_status}"
        else:
            badge = str((log or {}).get("error_kind") or "Fehler")
    elif response is not None or log is not None:
        status, badge = "ok", "ok"
    else:
        status, badge = "running", "läuft"  # settled by the caller once the position is known

    prompt_tokens, answer_tokens, thinking_tokens = _token_numbers(
        log, response[1] if response else None)
    payload = req.get("payload")
    model = (log or {}).get("model") or (payload.get("model") if isinstance(payload, dict) else None)

    info: list[str] = []
    if log is not None:
        parts = [f"Ergebnis {log.get('result')}"]
        for key, label in (("error_kind", "Art"), ("finish_reason", "finish_reason"),
                           ("http_status", "HTTP")):
            if log.get(key) not in (None, ""):
                parts.append(f"{label} {log[key]}")
        info.append("story-game.log: " + " · ".join(parts))
        if log.get("provider_error"):
            info.append(f"Provider: {log['provider_error']}")
    if shape is not None:
        quarters = shape.get("quarters")
        if isinstance(quarters, list) and quarters:
            shares = " · ".join(
                f"{round(100 * float(q.get('repeated_share', 0)))} %"
                for q in quarters if isinstance(q, dict))
            info.append(f"Denken, Wiederholungsanteil je Viertel: {shares}")
        keys = shape.get("schema_keys")
        if isinstance(keys, dict) and keys:
            top = sorted(keys.items(), key=lambda kv: (-_int(kv[1]) if _int(kv[1]) else 0, kv[0]))[:3]
            info.append("Häufigste Schemaschlüssel im Denken: "
                        + ", ".join(f"{k} ×{v}" for k, v in top))

    return {
        "type": "call", "call_id": call_id, "request_index": req_index,
        "response_index": response[0] if response else None,
        "indexes": [req_index] + ([response[0]] if response else []),
        "label": known or call_type or "Modellaufruf", "label_known": known is not None,
        "tech": call_type or "", "time": clock(req.get("timestamp")),
        "start": req.get("timestamp"), "end": (response[1] if response else req).get("timestamp"),
        "duration_s": None if duration is None else round(duration, 1) if duration < 10 else round(duration),
        "slow": duration is not None and duration > SLOW_SECONDS,
        "tokens": _tokens(log, response[1] if response else None),
        "status": status, "badge": badge, "failed": status == "error",
        "prompt_tokens": prompt_tokens, "answer_tokens": answer_tokens,
        "thinking_tokens": thinking_tokens, "model": model if isinstance(model, str) else "",
        "info": info, "limit": _is_limit(log), "http_status": http_status,
        "error_kind": (log or {}).get("error_kind"), "run_id": req.get("run_id"),
    }


def _step_item(index: int, entry: dict[str, object]) -> dict[str, object]:
    event = str(entry.get("event", "?"))
    label, tech = display_name(event)
    return {
        "type": "step", "index": index, "indexes": [index], "event": event, "label": label,
        "tech": tech, "time": clock(entry.get("timestamp")), "start": entry.get("timestamp"),
        "end": entry.get("timestamp"), "failed": False, "run_id": entry.get("run_id"),
    }


def _group_key(entry: dict[str, object]) -> tuple[str, str]:
    for field, kind in (("input_id", "input"), ("request_id", "request")):
        if entry.get(field):
            return str(entry[field]), kind
    return "", "none"


def _by_call(events: Iterable[dict[str, object]], name: str) -> dict[str, dict[str, object]]:
    return {str(e["call_id"]): e for e in events if e.get("event") == name and e.get("call_id")}


def _items_by_group(
    content: Sequence[dict[str, object]],
    log: Sequence[dict[str, object]],
    analysis: Sequence[dict[str, object]],
) -> dict[tuple[str, str], list[dict[str, object]]]:
    log_calls = _by_call(log, "llm.call")
    shapes = _by_call(analysis, "llm.reasoning_shape")
    requests: dict[str, tuple[int, dict[str, object]]] = {}
    responses: dict[str, tuple[int, dict[str, object]]] = {}
    for index, entry in enumerate(content):
        call_id = entry.get("call_id")
        if not call_id:
            continue
        if entry.get("event") == REQUEST:
            requests.setdefault(str(call_id), (index, entry))
        elif entry.get("event") == RESPONSE:
            responses.setdefault(str(call_id), (index, entry))
    groups: dict[tuple[str, str], list[dict[str, object]]] = {}
    for index, entry in enumerate(content):
        if entry.get("event") == NAME_EVENT:
            continue
        key = _group_key(entry)
        call_id = str(entry.get("call_id") or "")
        if entry.get("event") == RESPONSE and call_id in requests:
            continue
        if entry.get("event") == REQUEST and requests.get(call_id, (None,))[0] == index:
            item = _call_item(call_id, requests[call_id], responses.get(call_id),
                              log_calls.get(call_id), shapes.get(call_id))
        else:
            item = _step_item(index, entry)
        groups.setdefault(key, []).append(item)
    for items in groups.values():
        _name_start_quest(items)
    return groups


def _name_start_quest(items: list[dict[str, object]]) -> None:
    """In a game start, the main-quest call is named as part of the start."""

    if not _is_start(items):
        return
    for item in items:
        quest_call = item["type"] == "call" and item["tech"] == "main_quest_next"
        quest_step = item["type"] == "step" and str(item["event"]).startswith("derive_main_quest.")
        if quest_call or quest_step:
            item["label"] = START_QUEST_NAME


def _is_start(items: Sequence[dict[str, object]]) -> bool:
    return any(
        (item["type"] == "call" and item["tech"] in START_SCHEMAS)
        or (item["type"] == "step" and str(item["event"]).split(".")[0] in START_STEPS)
        for item in items
    )


def _attempt_bounds(
    key: str, items: list[dict[str, object]], analysis: Sequence[dict[str, object]]
) -> list[datetime]:
    bounds = [t for i in items if i["type"] == "step" and i.get("event") == ATTEMPT_START
              if (t := parse_time(i["start"])) is not None]
    if not bounds:
        bounds = [t for e in analysis if e.get("event") == "play_story_turn.start"
                  and e.get("input_id") == key and (t := parse_time(e.get("timestamp")))]
    return sorted(bounds)


def _split_attempts(
    items: list[dict[str, object]], bounds: list[datetime]
) -> list[list[dict[str, object]]]:
    buckets: list[list[dict[str, object]]] = [[] for _ in range(max(len(bounds), 1))]
    current = 0
    for item in items:
        time = parse_time(item["start"])
        if time is not None and bounds:
            current = max(bisect_right(bounds, time) - 1, 0)
        buckets[current].append(item)
    return [bucket for bucket in buckets if bucket]


CLEAN_CAUSES = {
    "momentary_condition": "momentaner Zustand",
    "unknown_condition": "unbekannter beendeter Zustand",
    "handle_in_text": "Kürzel im Text ersetzt",
    "followed_scene": "Figur folgt dem Schauplatz",
    "character_description": "Beschreibung einer Figur verworfen",
    "unusable_profile_text": "Steckbrief-Angabe unbrauchbar",
    "profile_already_filled": "Steckbrief-Feld schon ausgefüllt",
    "unusable_name": "Name nicht übernommen",
    "placed_in_scene": "Verbleib ergänzt oder übersetzt",
}


def _hint_events(log: Sequence[dict[str, object]]) -> list[dict[str, object]]:
    names = {"model_call_failed", "proposal_rejected", "proposal_item_dropped",
             "proposal_partially_approved", "proposal_approved", "proposal_item_cleaned"}
    return [e for e in log if e.get("event") in names]


def _hints(events: list[dict[str, object]]) -> list[str]:
    hints: list[str] = []
    dropped: Counter[str] = Counter()
    cleaned: Counter[str] = Counter()
    for event in events:
        name = event.get("event")
        if name == "model_call_failed":
            kind = f" ({event['error_kind']})" if event.get("error_kind") else ""
            hints.append(f"Modellaufruf fehlgeschlagen: {event.get('task', '?')}{kind}")
        elif name == "proposal_rejected":
            where = " ".join(str(event[k]) for k in ("area", "index") if k in event)
            parts = [str(event[k]) for k in ("code", "reason") if event.get(k)]
            hints.append("Vorschlag verworfen: " + ", ".join(parts + ([where] if where else [])))
        elif name == "proposal_item_dropped":
            dropped[str(event.get("area", "?"))] += 1
        elif name == "proposal_item_cleaned":
            cause = str(event.get("cause", "?"))
            cleaned[CLEAN_CAUSES.get(cause, cause)] += int(event.get("count") or 1)
    if dropped:
        hints.append("Einträge verworfen: " + ", ".join(f"{a} ×{n}" for a, n in dropped.items()))
    if cleaned:
        hints.append("Einträge bereinigt: " + ", ".join(f"{c} ×{n}" for c, n in cleaned.items()))
    return hints


DROP_CAUSES = {
    "unknown_reference": "Unbekannte Referenz",
    "invariant": "Regel verletzt",
    "dependency": "hängt an einem verworfenen Eintrag",
    "pair": "Teil eines Ortswechsels, dessen andere Hälfte fiel",
    "conflict": "widerspricht einem anderen Eintrag",
    "duplicate_name": "gibt es unter diesem Namen schon, umgeleitet",
    "same_as": "laut Modell schon vorhanden, umgeleitet",
    "not_a_thing": "laut Modell kein eigenständiger Gegenstand",
    "body_part": "nur Körperteil oder Geste einer Figur",
    "still_in_use": "stillzulegen, aber im selben Vorschlag noch benutzt",
    "location_without_successor": "Verbleib ohne neuen entfernt, der alte bleibt",
    "duplicate": "gilt schon",
    "superseded": "ein anderer Verbleib desselben Vorschlags geht vor",
    "only_mentioned": "nur in wörtlicher Rede genannt",
    "returned": "lag noch da, wieder aktiv und umgeleitet",
}


_KIND_FIELDS = ("entity_kind", "link_kind", "source_kind", "target_kind", "source_new", "target_new")


def _item_text(item: object) -> str:
    """Readable text of a dropped proposal item as the content file stored it."""

    if not isinstance(item, dict):
        return "" if item is None else str(item)
    return "; ".join(f"{k}: {v}" for k, v in item.items() if v not in (None, "", [], ()))


def _dropped_items(
    events: list[dict[str, object]], texts: dict[str, dict[str, object]]
) -> list[dict[str, object]]:
    """Dropped proposal items of one attempt with rule, position, reason and text."""

    rows: list[dict[str, object]] = []
    for event in events:
        if event.get("event") != "proposal_item_dropped":
            continue
        entry = texts.get(str(event.get("content_id")), {})
        cause = str(event.get("cause") or "")
        reason = DROP_CAUSES.get(cause, cause)
        domain_reason = entry.get("reason")
        if isinstance(domain_reason, str) and domain_reason:
            reason = f"{reason}: {domain_reason}"
        dependency = ""
        if event.get("dependency_area") is not None:
            dependency = f"{event['dependency_area']} {event.get('dependency_index', '?')}"
        kinds = {k: event[k] for k in _KIND_FIELDS if event.get(k) not in (None, "")}
        rows.append({
            "code": event.get("code") or "", "area": event.get("area", "?"),
            "index": event.get("index"), "reason": reason, "dependency": dependency,
            "text": _item_text(entry.get("item")), "cause": cause,
            "dependency_area": event.get("dependency_area"),
            "dependency_index": event.get("dependency_index"),
            "kinds": kinds, "content_id": event.get("content_id") or "",
            "time": event.get("timestamp"),
        })
    return rows


def _approval_seen(items: list[dict[str, object]]) -> bool:
    """True when the attempt reached the approval step (the count is not logged then)."""

    return any(i["type"] == "step" and i.get("event", "").startswith("approve_story_turn_changes.")
               for i in items)


def _settle_calls(items: list[dict[str, object]], last_of_group: bool) -> None:
    for position, item in enumerate(items):
        if item["type"] != "call" or item["status"] != "running":
            continue
        later = position < len(items) - 1 or not last_of_group
        if later:
            item["status"], item["badge"] = "noresponse", "keine Antwort"
        if item["status"] == "noresponse":
            item["failed"] = False


def _name_unknown_calls(items: list[dict[str, object]]) -> None:
    for position, item in enumerate(items):
        if item["type"] == "call" and not item["label_known"] and not item["tech"] in SCHEMA_NAMES:
            for later in items[position + 1:]:
                if later["type"] == "step" and later["label"] != later["event"] \
                        and later["event"].split(".")[0] != "select_story_turn_context":
                    item["label"] = later["label"]
                    break


def _attempt_label(items: list[dict[str, object]], hints_failed: list[dict[str, object]]) -> str:
    failed = next((i for i in items if i["type"] == "call" and i["failed"]), None)
    if failed is not None:
        if failed["limit"]:
            return f"{failed['label']} abgebrochen (Limit)"
        reason = f"HTTP {failed['http_status']}" if (failed["http_status"] or 0) >= 400 \
            else str(failed["error_kind"] or "Fehler")
        return f"{failed['label']}: {reason}"
    if hints_failed:
        task = str(hints_failed[0].get("task", "?"))
        return f"Fehler: {TASK_NAMES.get(task, task)}"
    return ""


def _request_kind(items: list[dict[str, object]], named: bool) -> str | None:
    """``start`` (game start) or ``scene`` (scene image), derived from the entries."""

    if _is_start(items):
        return "start"
    if any(i["type"] == "step" and str(i["event"]).startswith("generate_scene_image")
           for i in items):
        return "scene"
    return "scene" if named else None


def _run_names(
    content: Sequence[dict[str, object]], analysis: Sequence[dict[str, object]]
) -> tuple[dict[str, str], dict[str, str]]:
    """Run id -> name, and request id -> run id (also game start via its proposal).

    The names come from ``game_run.name`` content entries only; the operational
    and analysis files never carry a name. The game start request has no run yet:
    it is linked through ``proposal_id`` (analysis) to the confirming request.
    """

    names: dict[str, str] = {}
    request_run: dict[str, str] = {}
    for entry in content:
        if entry.get("event") != NAME_EVENT or not entry.get("run_id"):
            continue
        run_id = str(entry["run_id"])
        if isinstance(entry.get("name"), str) and entry["name"]:
            names[run_id] = entry["name"]  # type: ignore[assignment]
        if entry.get("request_id"):
            request_run[str(entry["request_id"])] = run_id
    proposal_of: dict[str, str] = {}
    confirm_of: dict[str, str] = {}
    run_of_confirm: dict[str, str] = {}
    for event in analysis:
        name, request_id = event.get("event"), event.get("request_id")
        if not request_id:
            continue
        if name == "propose_game_run.done" and event.get("proposal_id"):
            proposal_of[str(request_id)] = str(event["proposal_id"])
        elif name == "confirm_game_run_proposal.start" and event.get("proposal_id"):
            confirm_of[str(event["proposal_id"])] = str(request_id)
        elif name == "confirm_game_run_proposal.done" and event.get("run_id"):
            run_of_confirm[str(request_id)] = str(event["run_id"])
    for request_id, proposal in proposal_of.items():
        run_id = run_of_confirm.get(confirm_of.get(proposal, ""))
        if run_id:
            request_run.setdefault(request_id, run_id)
    return names, request_run


def _turn_number(
    starts: list[tuple[datetime | None, int]], end: datetime | None
) -> int | None:
    """The turn number logged at the start of the attempt that ends at ``end``."""

    if not starts:
        return None
    earlier = [n for t, n in starts if t is not None and end is not None and t <= end]
    return earlier[-1] if earlier else starts[0][1]


def _title(
    kind: str, name: str | None, turn_number: int | None, number: int, total: int,
    request_kind: str | None,
) -> str | None:
    if not name:
        return None
    if kind == "input":
        turn = f" · Zug {turn_number}" if turn_number is not None else ""
        return f"{name}{turn} · Versuch {number} von {total}"
    if request_kind:
        return f"{name} · {'Spielstart' if request_kind == 'start' else 'Szenenbild'}"
    return None


def build_overview(
    content: Sequence[dict[str, object]],
    log: Sequence[dict[str, object]] = (),
    analysis: Sequence[dict[str, object]] = (),
) -> list[Group]:
    by_group = _items_by_group(content, log, analysis)
    run_of_input = {str(e["input_id"]): str(e["run_id"]) for e in (*content, *analysis)
                    if e.get("run_id") and e.get("input_id")}
    run_to_input = {str(e["run_id"]): str(e["input_id"]) for e in (*content, *analysis)
                    if e.get("run_id") and e.get("input_id")}
    done_times: dict[str, list[datetime]] = {}
    for event in analysis:
        if event.get("event") == "play_story_turn.done" and (t := parse_time(event.get("timestamp"))):
            input_id = event.get("input_id") or run_to_input.get(str(event.get("run_id")))
            done_times.setdefault(str(input_id), []).append(t)
    hint_by_input: dict[str, list[dict[str, object]]] = {}
    for event in _hint_events(log):
        input_id = event.get("input_id") or run_to_input.get(str(event.get("run_id")))
        if input_id:
            hint_by_input.setdefault(str(input_id), []).append(event)

    texts = {str(e["content_id"]): e for e in content if e.get("content_id")}
    names, request_run = _run_names(content, analysis)
    named_requests = {str(e["request_id"]) for e in content
                      if e.get("event") == NAME_EVENT and e.get("request_id")}
    starts_by_input: dict[str, list[tuple[datetime | None, int]]] = {}
    for event in sorted(analysis, key=lambda e: str(e.get("timestamp"))):
        if event.get("event") == "play_story_turn.start" and event.get("input_id") \
                and _int(event.get("turn_number")) is not None:
            starts_by_input.setdefault(str(event["input_id"]), []).append(
                (parse_time(event.get("timestamp")), int(event["turn_number"])))  # type: ignore[call-overload]
    groups: list[Group] = []
    for (key, kind), items in by_group.items():
        bounds = _attempt_bounds(key, items, analysis) if kind == "input" else []
        buckets = _split_attempts(items, bounds)
        events = hint_by_input.get(key, []) if kind == "input" else []
        attempts: list[dict[str, object]] = []
        previous_end: datetime | None = None
        for number, bucket in enumerate(buckets, start=1):
            _settle_calls(bucket, number == len(buckets))
            _name_unknown_calls(bucket)
            start = parse_time(bucket[0]["start"])
            end = max((t for i in bucket if (t := parse_time(i["end"]))), default=start)
            lower = bounds[number - 1] if bounds and len(bounds) == len(buckets) else start
            upper = bounds[number] if bounds and number < len(bounds) and len(bounds) == len(buckets) else None
            mine = [e for e in events if (t := parse_time(e.get("timestamp"))) is None
                    or ((lower is None or t >= lower) and (upper is None or t < upper))]
            if number == 1 and bounds:
                mine = [e for e in events if (t := parse_time(e.get("timestamp"))) is None
                        or upper is None or t < upper]
            failed_hints = [e for e in mine if e.get("event") == "model_call_failed"]
            done = any((lower is None or t >= lower) and (upper is None or t < upper)
                       for t in done_times.get(key, []))
            label = _attempt_label(bucket, failed_hints)
            if done:
                status, label = "done", label or "fertig"
            elif label:
                status = "failed"
            elif kind == "request":
                # No turn behind it (game start, scene image): derive the state
                # from the calls themselves instead of waiting for a done marker.
                waiting = any(i["type"] == "call" and i["status"] == "running" for i in bucket)
                status, label = ("running", "läuft") if waiting else ("done", "fertig")
            elif number == len(buckets) and kind != "none":
                status, label = "running", "läuft"
            else:
                status, label = ("unknown", "") if kind == "none" else ("interrupted", "unterbrochen")
            # ``proposal_approved`` comes with every turn (since backend 0.5.10);
            # older logs only have the warning ``proposal_partially_approved``.
            partial = [e for e in mine if e.get("event") == "proposal_approved"] or [
                e for e in mine if e.get("event") == "proposal_partially_approved"
            ]
            approved_count = sum(_int(e.get("approved")) or 0 for e in partial) if partial else None
            dropped_logged = sum(_int(e.get("dropped")) or 0 for e in partial) if partial else None
            pause = seconds_between(previous_end, start)
            run_id = next((i["run_id"] for i in bucket if i["run_id"]), None)
            if kind == "request":
                run_id = run_id or request_run.get(key)
            elif run_id is None:
                run_id = run_of_input.get(key)
            name = names.get(str(run_id)) if run_id else None
            request_kind = _request_kind(bucket, key in named_requests) if kind == "request" else None
            turn_number = _turn_number(starts_by_input.get(key, []), end) if kind == "input" else None
            attempts.append({
                "name": name, "turn_number": turn_number, "request_kind": request_kind,
                "title": _title(kind, name, turn_number, number, len(buckets), request_kind),
                "number": number, "total": len(buckets), "start": bucket[0]["start"],
                "duration_s": round(seconds_between(start, end) or 0),
                "pause_s": round(pause) if pause is not None and pause > PAUSE_MIN_SECONDS else None,
                "status": status, "label": label, "failed": status == "failed",
                "hints": _hints(mine), "dropped": _dropped_items(mine, texts),
                "approved": approved_count, "dropped_logged": dropped_logged, "approval_seen": _approval_seen(bucket),
                "run_id": run_id,
                "items": bucket,
            })
            previous_end = end
        groups.append({"key": key, "kind": kind, "attempts": attempts})
    return groups


def filter_overview(
    groups: list[Group], matching: set[int] | None = None, only_failures: bool = False
) -> list[Group]:
    """Copy of the overview with only matching entries and, optionally, failures."""

    result: list[Group] = []
    for group in groups:
        attempts = []
        for attempt in group["attempts"]:  # type: ignore[attr-defined]
            if only_failures and not attempt["failed"]:
                continue
            items = [i for i in attempt["items"]
                     if (matching is None or matching.intersection(i["indexes"]))
                     and (not only_failures or i["failed"])]
            if items:
                attempts.append({**attempt, "items": items})
        if attempts:
            result.append({**group, "attempts": attempts})
    return result
