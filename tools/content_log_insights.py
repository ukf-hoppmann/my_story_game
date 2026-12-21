"""Targeted views on top of ``build_overview``: turns, dropped items, calls, texts.

Pure functions for ``tools.content_log_web``; independent of the backend and
read-only. Every number comes from the existing logs; what a log does not
contain stays ``None`` (the page then shows "–" instead of guessing).
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence

from tools.content_log_glossary import AREA_LABELS, CAUSE_LABELS, rule_help
from tools.content_log_overview import STEP_NAMES, Group, display_name
from tools.content_log_view import sections_for

NO_CODE = "_none"  # filter value for items without a rule code (follow-up drops)
PARTS = ["system", "user", "reasoning", "answer", "result"]
STORY, EXTRACTION = STEP_NAMES["generate_story"], STEP_NAMES["extract_story_turn_changes"]


def turn_id(group: Group, attempt: dict[str, object]) -> str:
    return f"{group['key']}:{attempt['number']}"


def _attempts(groups: list[Group]):
    for group in groups:
        for attempt in group["attempts"]:  # type: ignore[attr-defined]
            yield group, attempt


def _calls(attempt: dict[str, object]) -> list[dict[str, object]]:
    return [i for i in attempt["items"] if i["type"] == "call"]  # type: ignore[attr-defined]


def _sum(values: list[float | int | None]) -> float | int | None:
    known = [v for v in values if v is not None]
    return sum(known) if known else None


def turn_rows(groups: list[Group]) -> list[dict[str, object]]:
    """One row per attempt: status, durations, thinking tokens, approved/dropped."""

    rows: list[dict[str, object]] = []
    for group, attempt in _attempts(groups):
        calls = _calls(attempt)
        dropped = len(attempt["dropped"])  # type: ignore[arg-type]
        approved = attempt.get("approved")
        rows.append({
            "turn": turn_id(group, attempt), "input": group["key"], "kind": group["kind"],
            "title": attempt["title"], "name": attempt["name"],
            "turn_number": attempt["turn_number"], "request_kind": attempt["request_kind"],
            "number": attempt["number"], "total": attempt["total"], "start": attempt["start"],
            "status": attempt["status"], "label": attempt["label"],
            "duration_s": attempt["duration_s"],
            "story_s": _sum([c["duration_s"] for c in calls if c["label"] == STORY]),
            "extraction_s": _sum([c["duration_s"] for c in calls if c["label"] == EXTRACTION]),
            "thinking_tokens": _sum([c["thinking_tokens"] for c in calls]),
            "approved": approved, "approved_all": approved is None and dropped == 0
            and bool(attempt.get("approval_seen")),
            "dropped": dropped, "calls": len(calls), "hints": attempt["hints"],
        })
    return rows


def kpis(rows: list[dict[str, object]]) -> dict[str, object]:
    done = [r for r in rows if r["status"] == "done"]
    total = _sum([r["duration_s"] for r in done])
    extraction = _sum([r["extraction_s"] for r in done])
    return {
        "finished": len(done), "attempts": len(rows),
        "avg_duration_s": round(total / len(done)) if done and total is not None else None,
        "extraction_share": round(extraction / total, 2) if total and extraction is not None else None,
        "approved": _sum([r["approved"] for r in rows]) or 0,
        "dropped": sum(int(r["dropped"]) for r in rows),  # type: ignore[call-overload]
    }


def _facets(rows: list[dict[str, object]], key: str) -> list[dict[str, object]]:
    counts = Counter(str(r[key]) for r in rows)
    ordered = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return [{key if key == "code" else key: value, "count": n} for value, n in ordered]


def dropped_rows(
    groups: list[Group], code: str | None = None, area: str | None = None,
    cause: str | None = None, turn: str | None = None,
) -> dict[str, object]:
    """All dropped items with filters; facets count the items of the chosen turn."""

    code = "" if code == NO_CODE else code
    rows: list[dict[str, object]] = []
    for group, attempt in _attempts(groups):
        for item in attempt["dropped"]:
            rows.append({
                **item, "turn": turn_id(group, attempt), "input": group["key"],
                "title": attempt["title"], "number": attempt["number"], "total": attempt["total"],
                "rule_help": rule_help(str(item["code"])),
                "cause_label": CAUSE_LABELS.get(str(item["cause"]), str(item["cause"])),
                "area_label": AREA_LABELS.get(str(item["area"]), str(item["area"])),
            })
    in_turn = [r for r in rows if turn is None or r["turn"] == turn]
    shown = [r for r in in_turn
             if (code is None or r["code"] == code) and (area is None or r["area"] == area)
             and (cause is None or r["cause"] == cause)]
    return {
        "rows": shown, "total": len(in_turn),
        "codes": _facets(in_turn, "code"), "areas": _facets(in_turn, "area"),
        "causes": _facets(in_turn, "cause"),
    }


def call_rows(groups: list[Group]) -> list[dict[str, object]]:
    """Every model call, longest first (calls without a duration last)."""

    rows: list[dict[str, object]] = []
    for group, attempt in _attempts(groups):
        for call in _calls(attempt):
            answer, thinking = call["answer_tokens"], call["thinking_tokens"]
            rows.append({
                **{k: call[k] for k in ("call_id", "label", "tech", "model", "duration_s", "slow",
                                        "status", "badge", "failed", "tokens", "prompt_tokens",
                                        "answer_tokens", "thinking_tokens", "time")},
                "thinking_share": round(thinking / answer, 2) if answer and thinking is not None else None,
                "turn": turn_id(group, attempt), "input": group["key"],
                "title": attempt["title"],
                "number": attempt["number"], "total": attempt["total"],
            })
    rows.sort(key=lambda r: -(r["duration_s"] if r["duration_s"] is not None else -1))
    return rows


def _joined(entry: dict[str, object] | None, titles: set[str]) -> str | None:
    if entry is None:
        return None
    parts = [body for title, body, _ in sections_for(entry, True) if title in titles]
    text = "\n\n".join(parts)
    return text or None


def _part(text: str | None) -> dict[str, object] | None:
    return None if text is None else {"size": len(text), "text": text}


def _result_text(
    label: str, attempt: dict[str, object], position: int, content: Sequence[dict[str, object]]
) -> str | None:
    if label == EXTRACTION:
        approved = attempt.get("approved")
        dropped = attempt.get("dropped_logged") or len(attempt["dropped"])  # type: ignore[arg-type]
        if approved is not None:
            text = f"{approved} übernommen, {dropped} verworfen"
            lines = [f"{d['area']} {d['index']}: {d['code'] or d['cause']}"
                     for d in attempt["dropped"]]  # type: ignore[attr-defined]
            return "\n".join([text, *lines])
        if attempt.get("approval_seen"):
            return "Freigabe: nichts verworfen (die Anzahl der übernommenen Änderungen wird nicht geloggt)."
        return None
    for item in attempt["items"][position + 1:]:  # type: ignore[index]
        if item["type"] == "step" and item["tech"] != "request" and display_name(item["event"])[0] == label:
            return _joined(content[item["index"]], {"text", "result", "content"}) \
                or "\n\n".join(b for _, b, _ in sections_for(content[item["index"]], True)) or None
    return None


def text_grid(
    groups: list[Group], content: Sequence[dict[str, object]], input_id: str, number: int
) -> dict[str, object]:
    """Rows = model calls of one attempt, columns = the five text parts in fixed order."""

    steps: list[dict[str, object]] = []
    title = None
    for group, attempt in _attempts(groups):
        if group["key"] != input_id or attempt["number"] != number:
            continue
        title = attempt["title"]
        for position, item in enumerate(attempt["items"]):  # type: ignore[attr-defined]
            if item["type"] != "call":
                continue
            request = content[item["request_index"]]
            answer = content[item["response_index"]] if item["response_index"] is not None else None
            result = _result_text(str(item["label"]), attempt, position, content)
            steps.append({
                "id": item["call_id"], "label": item["label"], "tech": item["tech"],
                "time": item["time"], "badge": item["badge"], "status": item["status"],
                "parts": {
                    "system": _part(_joined(request, {"system"})),
                    "user": _part(_joined(request, {"user"})),
                    "reasoning": _part(_joined(answer, {"Reasoning"})),
                    "answer": _part(_joined(answer, {"content", "body"})),
                    "result": _part(result),
                },
                "content_ids": [c for e in (request, answer) if e and (c := e.get("content_id"))],
            })
    return {"turn": f"{input_id}:{number}", "title": title, "parts": PARTS, "steps": steps}


def _flow(attempt: dict[str, object]) -> list[dict[str, object]]:
    """The attempt's steps in order: model calls with duration and result badge,
    plus the named workflow steps (time only)."""

    flow: list[dict[str, object]] = []
    for item in attempt["items"]:  # type: ignore[attr-defined]
        if item["type"] == "call":
            flow.append({k: item[k] for k in ("type", "label", "tech", "time", "duration_s", "slow",
                                              "status", "badge", "failed", "call_id", "model",
                                              "tokens")})
        elif item["label"] != item["event"] and item["tech"] not in ("request",):
            flow.append({"type": "step", "label": item["label"], "tech": item["tech"],
                         "time": item["time"], "duration_s": None, "slow": False,
                         "status": None, "badge": None, "failed": False,
                         "call_id": None, "model": "", "tokens": ""})
    return flow


def turn_detail(
    groups: list[Group], content: Sequence[dict[str, object]], turn: str
) -> dict[str, object] | None:
    """Everything for the detail page of one attempt, or ``None`` if it is unknown."""

    rows = turn_rows(groups)
    ids = [str(r["turn"]) for r in rows]
    if turn not in ids:
        return None
    at = ids.index(turn)
    row = rows[at]
    input_id, _, number = turn.rpartition(":")
    attempt = next(a for g, a in _attempts(groups) if turn_id(g, a) == turn)
    dropped = dropped_rows(groups, turn=turn)["rows"]
    return {
        **row, "dropped_count": row["dropped"], "steps": _flow(attempt),
        "grid": text_grid(groups, content, input_id, int(number)), "dropped": dropped,
        "prev": ids[at - 1] if at > 0 else None,
        "next": ids[at + 1] if at + 1 < len(ids) else None,
    }
