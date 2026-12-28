"""Läufe (Zug × Variante × Wiederholung) ausführen und Benchmarks schreiben.

``bench.jsonl`` enthält nur Zahlen, Handles, Enums und IDs, nie Text; die
Texte (Prompts, Antworten, Denken) stehen getrennt in ``bench.content.jsonl``
und sind über ``bench_id`` verknüpft (gleiches Zwei-Dateien-Prinzip wie im
Spiel). Ein abgebrochener Lauf lässt bereits geschriebene Zeilen gültig stehen;
ein erneuter Lauf überspringt, was in ``bench.jsonl`` schon steht.
"""

from __future__ import annotations

import json
import sys
import uuid
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from story_game.application.world_approval.approve_story_turn_changes import (
    ApproveStoryTurnChangesRequest,
    build_approve_story_turn_changes,
)
from story_game.application.contracts import Failure
from story_game.application.diagnostics import (
    ProposalItemDropped,
    ProposalPartiallyApproved,
    ProposalRejected,
)
from story_game.application.extract_story_turn_changes import ExtractedTurnChanges
from story_game.application.llm import GenerationTask
from story_game.application.select_extraction_excerpt import (
    SelectExtractionExcerptRequest,
    build_extraction_excerpt_selection,
)
from story_game.application.story_prompt_sections import extraction_projection
from story_game.domain import StableId

from . import changes
from .language import count_english
from .model import ReasoningChoice
from .turns import StoredTurn, read_lines
from .variants import (
    CaptureDiagnostics,
    Services,
    TurnInput,
    Variant,
    VariantOutcome,
)
from .world import WorldSource

Key = tuple[str, str, int, int | None, str | None]
"""Zug-Versuch, Variante, Wiederholung, Token-Limit, Denk-Einstellung."""

TWO_STEP_VARIANTS = frozenset({"V3"})
"""(Inhalts-ID des Zugs, Variante, Wiederholung, Limit-Option)"""


@dataclass(frozen=True, slots=True)
class PreparedTurn:
    input: TurnInput
    base_revision: int
    estimated: bool
    world_matches_log: bool
    reference: tuple[changes.ChangeTuple, ...] | None
    """Im Spiel freigegebene Änderungen; ``None``, wenn der Zug nicht festgeschrieben wurde."""
    full_handles: frozenset[str]
    reference_note: str = ""
    """Warum es keine Spiel-Referenz gibt (leer, wenn es eine gibt)."""


def resolve_base(turn: StoredTurn, world: WorldSource) -> tuple[int, bool] | None:
    """Basisrevision des Zugs: aus dem Log, sonst geschätzt über den Zeitpunkt."""

    if turn.base_revision is not None:
        return turn.base_revision, False
    estimated = world.revision_before(turn.run_id, turn.timestamp)
    return (estimated, True) if estimated is not None else None


def prepare_turn(turn: StoredTurn, world: WorldSource) -> PreparedTurn:
    """Welt, Eingabe und Extraktions-Ausschnitt des Zugs so aufbauen, wie das Spiel es tat."""

    base = resolve_base(turn, world)
    if base is None:
        raise LookupError("Keine Basisrevision ermittelbar (kein Log-Feld, keine frühere Revision)")
    revision, estimated = base
    state = world.load_state(turn.run_id, revision)
    stored = world.load_input(turn.run_id, turn.input_id)
    controlled = world.controlled_ids(turn.run_id, stored.issuer, stored.subject)
    selected = build_extraction_excerpt_selection().apply(
        SelectExtractionExcerptRequest(state.world, controlled, turn.narration.strip())
    )
    if isinstance(selected, Failure):
        raise LookupError(f"Kontextauswahl fehlgeschlagen: {selected.error}")
    projection = extraction_projection(selected.data)
    reference = None
    committed = world.committed_turn(turn.run_id, turn.input_id)
    if committed is None:
        note = "keine Spiel-Referenz: Eingabe wurde im Spiel nicht festgeschrieben"
    elif committed.based_on != revision:
        note = f"keine Spiel-Referenz: Spiel schrieb auf Revision {committed.based_on} fest"
    else:
        note = ""
        after = world.load_state(turn.run_id, committed.resulting)
        reference = changes.reference_tuples(state.world, after.world, projection)
    full = frozenset(
        (*projection.detailed_handles, *projection.link_handles, *projection.fact_handles)
    )
    return PreparedTurn(
        TurnInput(turn, state, selected.data, stored.text, controlled),
        revision,
        estimated,
        projection.text.strip() == turn.logged_world.strip(),
        reference,
        full,
        note,
    )


def read_results(path: Path) -> Iterator[dict[str, Any]]:
    yield from (e for e in read_lines([path] if path.exists() else []) if e.get("event") == "bench.run")


def key_of(line: dict[str, Any]) -> Key | None:
    content, variant, repeat = line.get("source_content_id"), line.get("variant"), line.get("repeat")
    if isinstance(content, str) and isinstance(variant, str) and isinstance(repeat, int):
        limit = line.get("limit_override")
        reasoning = line.get("reasoning_override")
        return (
            content, variant, repeat,
            limit if isinstance(limit, int) else None,
            reasoning if isinstance(reasoning, str) else None,
        )
    return None


def done_keys(path: Path) -> set[Key]:
    return {key for line in read_results(path) if (key := key_of(line)) is not None}


V0Key = tuple[str, int, int | None]
"""Zug-Versuch, Wiederholung, Token-Limit eines V0-Laufs mit vollem Denken."""


def prior_v0(path: Path) -> dict[V0Key, tuple[changes.ChangeTuple, ...]]:
    """Gültige V0-Läufe ohne Denk-Einstellung: die Vergleichsbasis aller anderen Läufe."""

    found = {}
    for line in read_results(path):
        key = key_of(line)
        if (
            key is not None and key[1] == "V0" and key[4] is None
            and (line.get("result") or {}).get("valid")
        ):
            found[(key[0], key[2], key[3])] = changes.from_json(line.get("changes"))
    return found


def v0_basis(
    known: dict[V0Key, tuple[changes.ChangeTuple, ...]], content: str, repeat: int, limit: int | None
) -> tuple[changes.ChangeTuple, ...] | None:
    """V0 mit vollem Denken: gleiches Limit bevorzugt, sonst eines mit anderem Limit."""

    if (content, repeat, limit) in known:
        return known[(content, repeat, limit)]
    for (other, number, _), tuples in known.items():
        if other == content and number == repeat:
            return tuples
    return None


SINGLE_CALL_MATRIX: tuple[ReasoningChoice | None, ...] = (
    None, ReasoningChoice("none"), ReasoningChoice("low"),
)
"""``--matrix`` für Varianten mit einem Aufruf: an (wie im Spiel), aus, wenig."""

TWO_STEP_MATRIX: tuple[ReasoningChoice | None, ...] = (
    None,
    ReasoningChoice(events="none", extraction="none"),
    ReasoningChoice(events="none", extraction="low"),
    ReasoningChoice(events="none"),
)
"""``--matrix`` für V3 (Ereignisse/Zuordnung): an/an, aus/aus, aus/wenig, aus/an."""


def settings_for(
    variant: Variant, *, matrix: bool, reasoning: ReasoningChoice | None
) -> tuple[ReasoningChoice | None, ...]:
    if not matrix:
        return (reasoning,)
    return TWO_STEP_MATRIX if variant.id in TWO_STEP_VARIANTS else SINGLE_CALL_MATRIX


def reasoning_label(reasoning: ReasoningChoice | None, variant: Variant) -> str | None:
    if reasoning is None:
        return None
    return reasoning.label(two_step=variant.id in TWO_STEP_VARIANTS)


def rejection_of(capture: CaptureDiagnostics, kind: str) -> str:
    for event in capture.recorded:
        if isinstance(event, ProposalRejected):
            if event.code is not None:
                return event.code.name.lower()
            if event.ref_shape is not None:
                return f"{kind}.{event.ref_shape.value}"
    return kind


def check_domain(prepared: PreparedTurn, outcome: VariantOutcome) -> dict[str, Any]:
    """Freigabe-Prüfung des Backends, ohne zu speichern.

    Seit TASK-091 verwirft die Freigabe ungültige Einträge einzeln; ``dropped``
    zählt sie, ``dropped_codes`` nennt je Regelcode (oder Ursache) die Anzahl.
    """

    if outcome.candidate is None or outcome.projection is None:
        return {"approved": None, "rejection": None, "dropped": None, "dropped_codes": None}
    capture = CaptureDiagnostics()
    approved = build_approve_story_turn_changes(StableId.new, capture).apply(
        ApproveStoryTurnChangesRequest(
            prepared.input.state, ExtractedTurnChanges(outcome.candidate, outcome.projection)
        )
    )
    if isinstance(approved, Failure):
        return {
            "approved": False,
            "rejection": rejection_of(capture, approved.error.kind.value),
            "dropped": None,
            "dropped_codes": None,
        }
    codes: dict[str, int] = {}
    for event in capture.recorded:
        if isinstance(event, ProposalItemDropped):
            name = event.code.value if event.code is not None else event.cause.value
            codes[name] = codes.get(name, 0) + 1
    dropped = sum(codes.values())
    return {
        "approved": True,
        "rejection": None,
        "dropped": dropped,
        "dropped_codes": dict(sorted(codes.items())),
    }


def build_line(
    *,
    session: str,
    bench_id: str,
    prepared: PreparedTurn,
    variant: Variant,
    repeat: int,
    limit: int | None,
    reasoning: str | None = None,
    generation: dict[str, Any],
    outcome: VariantOutcome,
    v0: tuple[changes.ChangeTuple, ...] | None,
) -> dict[str, Any]:
    turn = prepared.input.turn
    candidate = outcome.candidate
    tuples: tuple[changes.ChangeTuple, ...] = ()
    if candidate is not None and outcome.projection is not None:
        tuples = changes.candidate_tuples(candidate, outcome.projection, prepared.input.state.world)
    by_area = (
        None
        if candidate is None
        else {area: len(getattr(candidate, area)) for area in changes.AREAS}
    )
    with_game = None
    if candidate is not None and prepared.reference is not None:
        with_game = changes.compare(tuples, prepared.reference).as_json()
    with_v0 = None
    if candidate is not None and v0 is not None and (variant.id != "V0" or reasoning is not None):
        with_v0 = changes.compare(tuples, v0).as_json()
    outside = None
    if prepared.reference is not None and outcome.visible_handles:
        outside = changes.outside_excerpt(prepared.reference, outcome.visible_handles)
    evidence = outcome.evidence
    domain = check_domain(prepared, outcome)
    two_step = outcome.two_step
    line = {
        "event": "bench.run",
        "timestamp": datetime.now(UTC).isoformat(timespec="seconds"),
        "bench_id": bench_id,
        "session": session,
        "run_id": turn.run_id,
        "input_id": turn.input_id,
        "source_content_id": turn.content_id,
        "variant": variant.id,
        "repeat": repeat,
        "limit_override": limit,
        "reasoning_override": reasoning,
        "generation": generation,
        "turn": {
            "narration_chars": len(turn.narration),
            "base_revision": prepared.base_revision,
            "base_revision_estimated": prepared.estimated,
            "world_matches_log": prepared.world_matches_log,
            "game_reference": prepared.reference is not None,
        },
        "excerpt": {
            "entities": outcome.excerpt.entities,
            "links": outcome.excerpt.links,
            "facts": outcome.excerpt.facts,
            "truncated": outcome.excerpt.truncated,
            "name_hits": outcome.excerpt.name_hits,
            "name_list": outcome.excerpt.name_list,
        },
        "calls": [call.numbers() for call in outcome.calls],
        "duration_s": round(
            sum(call.duration_s for call in outcome.calls)
            if outcome.wall_s is None
            else outcome.wall_s,
            2,
        ),
        "result": {
            "valid": candidate is not None,
            "error": outcome.error,
            "changes_by_area": by_area,
            "language": None if candidate is None else count_english(candidate),
            "evidence": {
                "items": evidence.items,
                "with_evidence": evidence.with_evidence,
                "found": evidence.found,
            },
            "approved": domain["approved"],
            "rejection": domain["rejection"],
            "dropped": domain["dropped"],
            "dropped_codes": domain["dropped_codes"],
        },
        "agreement": {
            "with_v0": with_v0,
            "with_game": with_game,
            "reference_outside_excerpt": outside,
        },
        "changes": changes.to_json(tuples),
    }
    if two_step is not None:
        line["two_step"] = {
            "events": two_step.events,
            "new_events": two_step.new_events,
            "handles": two_step.handles,
            "unknown_handles": two_step.unknown_handles,
            "register_entries": two_step.register_entries,
        }
    return line


def build_content(bench_id: str, outcome: VariantOutcome, prepared: PreparedTurn) -> dict[str, Any]:
    turn = prepared.input.turn
    return {
        "event": "bench.content",
        "timestamp": datetime.now(UTC).isoformat(timespec="seconds"),
        "bench_id": bench_id,
        "run_id": turn.run_id,
        "input_id": turn.input_id,
        "calls": [call.texts() for call in outcome.calls],
    }


def append_json(path: Path, entry: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")


def summary(line: dict[str, Any]) -> str:
    result, call_numbers = line["result"], line["calls"]
    thinking = sum(c.get("reasoning_tokens") or 0 for c in call_numbers)
    status = "gültig" if result["valid"] else f"Fehler ({result['error']})"
    dropped = result.get("dropped")
    approval = {
        True: "angenommen" + (f", {dropped} Einträge verworfen" if dropped else ""),
        False: f"verworfen ({result['rejection']})",
        None: "–",
    }[result["approved"]]
    steps = ""
    if len(call_numbers) > 1:
        steps = " (" + ", ".join(
            f"{c['step']} {c['duration_s']:.0f} s/{c.get('reasoning_tokens') or 0} Denken"
            for c in call_numbers
        ) + ")"
    return (
        f"{line['variant']} Wdh. {line['repeat']}: {status}, {line['duration_s']:.0f} s, "
        f"Denken {thinking} Token{steps}, Freigabe {approval}"
    )


def run_bench(
    turns: list[StoredTurn],
    variants: list[Variant],
    *,
    repeat: int,
    limit: int | None,
    reasoning: ReasoningChoice | None = None,
    matrix: bool = False,
    world: WorldSource,
    services_for: Callable[[], Services],
    generation_of: Callable[[], dict[str, Any]],
    bench_path: Path,
    content_path: Path,
    out: Any = None,
) -> int:
    """Alle fehlenden Läufe ausführen; Rückgabe: Anzahl neu geschriebener Zeilen."""

    out = out or sys.stdout
    ordered = sorted(variants, key=lambda item: item.id != "V0")  # V0 zuerst: Vergleichsbasis
    done = done_keys(bench_path)
    earlier_v0 = prior_v0(bench_path)
    session = uuid.uuid4().hex
    written = 0
    services = services_for()
    noticed: set[str] = set()
    for turn in turns:
        missing = [
            (number, variant, choice)
            for number in range(1, repeat + 1)
            for variant in ordered
            for choice in settings_for(variant, matrix=matrix, reasoning=reasoning)
            if (turn.content_id, variant.id, number, limit, reasoning_label(choice, variant))
            not in done
        ]
        label = f"{turn.run_id[:8]}/{turn.input_id[:8]}"
        if not missing:
            print(f"{label}: schon gemessen, übersprungen", file=out)
            continue
        try:
            prepared = prepare_turn(turn, world)
        except (LookupError, ValueError, OSError) as error:
            print(f"{label}: nicht ladbar ({error})", file=sys.stderr)
            continue
        marker = " (Revision geschätzt)" if prepared.estimated else ""
        match = "" if prepared.world_matches_log else ", Weltausschnitt weicht vom Log ab"
        print(f"{label}: Revision {prepared.base_revision}{marker}{match}", file=out)
        if prepared.reference_note:
            print(f"  {prepared.reference_note}", file=out)
        for variant in dict.fromkeys(variant for _, variant, _ in missing):
            notices = getattr(variant, "notices", None)
            for notice in notices(prepared.input, services) if notices else ():
                if notice not in noticed:
                    noticed.add(notice)
                    print(notice, file=out)
        for number, variant, choice in missing:
            services.runner.use(choice)
            outcome = variant.run(prepared.input, services)
            setting = reasoning_label(choice, variant)
            v0 = v0_basis(earlier_v0, turn.content_id, number, limit)
            bench_id = uuid.uuid4().hex
            line = build_line(
                session=session, bench_id=bench_id, prepared=prepared, variant=variant,
                repeat=number, limit=limit, reasoning=setting, generation=generation_of(),
                outcome=outcome, v0=v0,
            )
            append_json(content_path, build_content(bench_id, outcome, prepared))
            append_json(bench_path, line)
            written += 1
            print("  " + summary(line), file=out)
            if variant.id == "V0" and setting is None and line["result"]["valid"]:
                earlier_v0[(turn.content_id, number, limit)] = changes.from_json(line["changes"])
    return written


__all__ = ["run_bench", "done_keys", "prepare_turn", "build_line"]
